"""Account balance, top-ups, and API access for the signed-in customer (the website's My Devices page).
The API itself, used with keys from programs, is in v1.py."""
import hashlib
import ipaddress
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from .. import billing, mailer, notify, payments, pricing, ratelimit, store
from ..config import settings
from ..db import get_db
from ..models import ApiApplication, ApiKey, AuditLog, BalanceTxn, TopUp, User, now
from ..security import check_password, client_ip, require_user

router = APIRouter(prefix='/api')

KEY_ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
KEY_PREFIX = 'mcy_live_'
MAX_KEYS = 5
VOLUMES = ('1-5', '6-20', '21-100', '100+')


def iso(dt):
    return dt.isoformat() if dt else None


def wallet_json(db: DB, u: User):
    s = billing.state(db, u)
    return {'balance': s['balance'], 'credit_limit': s['credit_limit'], 'available': s['available'], 'debt': s['debt'],
            'debt_since': iso(s['debt_since']), 'due_at': iso(s['due_at']), 'overdue': s['overdue'], 'grace_days': s['grace_days'],
            'currency': 'USD'}


def txn_json(t: BalanceTxn):
    return {'id': t.id, 'kind': t.kind, 'amount': t.amount, 'balance_after': t.balance_after, 'order_no': t.order.no if t.order else t.card_order.no if t.card_order else None,
            'topup_no': t.topup.no if t.topup else None, 'note': t.note, 'created_at': iso(t.created_at)}


def topup_json(t: TopUp):
    return {'no': t.no, 'amount': t.amount, 'amount_cny': t.amount_cny, 'rate': t.rate, 'pay_method': t.pay_method, 'status': t.status,
            'created_at': iso(t.created_at), 'paid_at': iso(t.paid_at)}


def txns(db: DB, user_id, limit=50, before=None):
    q = select(BalanceTxn).where(BalanceTxn.user_id == user_id)
    if before:
        q = q.where(BalanceTxn.id < before)
    return db.execute(q.order_by(BalanceTxn.id.desc()).limit(limit)).scalars().all()


@router.get('/wallet')
def wallet(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = txns(db, user.id, 51)
    return dict(wallet_json(db, user), txns=[txn_json(t) for t in rows[:50]], more=len(rows) > 50,
                topup_min=billing.TOPUP_MIN, topup_max=billing.TOPUP_MAX, rate=str(store.rate(db)), methods=store.pay_methods(db))


@router.get('/wallet/txns')
def wallet_txns(before: int, user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = txns(db, user.id, 51, before)
    return {'txns': [txn_json(t) for t in rows[:50]], 'more': len(rows) > 50}


class TopUpQuoteIn(BaseModel):
    amount: int                 # US cents
    pay_method: str = 'alipay'


class TopUpIn(TopUpQuoteIn, payments.CheckoutAmount):
    lang: str = 'en'


def _topup_quote(db, body):
    if body.pay_method not in store.pay_methods(db):
        raise HTTPException(400, 'bad_pay_method')
    if not billing.TOPUP_MIN <= body.amount <= billing.TOPUP_MAX or body.amount % 100:
        raise HTTPException(400, 'bad_amount')
    rate = store.rate(db)
    return {'total': body.amount, 'total_cny': pricing.to_cny(body.amount, rate) if body.pay_method == 'alipay' else 0,
            'rate': str(rate)}


@router.post('/wallet/topups/quote')
def topup_quote(body: TopUpQuoteIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    return _topup_quote(db, body)


@router.post('/wallet/topups')
def new_topup(body: TopUpIn, idempotency_key: str | None = Header(None), user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('topup:user:%d' % user.id, 20, 3600)
    user, key, fingerprint, local_no = payments.browser_intent(db, user, idempotency_key, body, 'topup')
    if local_no:
        t = my_topup(db, user, local_no)
    else:
        t = _create_topup(db, user, body)
        payments.record_intent(db, user, key, fingerprint, t.no)
    db.commit()
    url = payments.link(db, t) if t.status == 'unpaid' else None
    db.commit()
    return dict(topup_json(t), pay_url=url)


def _create_topup(db, user, body):
    quote = _topup_quote(db, body)
    payments.check_amount(quote['total'], quote['total_cny'], body.max_total, body.expected_total_cny)
    unpaid = db.execute(select(func.count()).select_from(TopUp).where(TopUp.user_id == user.id, TopUp.status == 'unpaid')).scalar_one()
    if unpaid >= 5:
        raise HTTPException(429, 'too_many_unpaid')
    t = TopUp(no=billing.new_topup_no(db), user_id=user.id, amount=body.amount, rate=quote['rate'],
              amount_cny=quote['total_cny'], pay_method=body.pay_method,
              lang=mailer.lang_of(body.lang))
    db.add(t)
    db.flush()
    return t


@router.post('/wallet/topups/{no}/pay')
def topup_pay_again(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    t = my_topup(db, user, no, lock=True)
    if t.status != 'unpaid':
        raise HTTPException(409, 'not_unpaid')
    url = payments.link(db, t)
    db.commit()
    return dict(topup_json(t), pay_url=url)


def my_topup(db: DB, user: User, no, lock=False):
    q = select(TopUp).where(TopUp.no == no, TopUp.user_id == user.id)
    t = db.execute(q.with_for_update() if lock else q).scalar_one_or_none()
    if not t:
        raise HTTPException(404, 'not_found')
    return t


@router.get('/wallet/topups/{no}')
def get_topup(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    return topup_json(my_topup(db, user, no))


def dev_pay_topup(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Development only: behave as if the payment gateway confirmed the top-up."""
    if not settings.dev_mode:
        raise HTTPException(404, 'not_found')
    t = my_topup(db, user, no, lock=True)
    billing.credit_topup(db, t, 'DEV-' + t.no, {'dev': True})
    db.commit()
    return topup_json(t)


if settings.dev_mode:
    router.add_api_route('/dev/topups/{no}/pay', dev_pay_topup, methods=['POST'])


# ---------- API access ----------

def key_json(k: ApiKey):
    return {'id': k.id, 'name': k.name, 'hint': '%s…%s' % (k.prefix, k.last4), 'scope': k.scope,
            'allowed_ips': [x for x in (k.allowed_ips or '').split(',') if x], 'created_at': iso(k.created_at),
            'last_used_at': iso(k.last_used_at), 'last_used_ip': k.last_used_ip}


def latest_application(db: DB, user_id):
    return db.execute(select(ApiApplication).where(ApiApplication.user_id == user_id).order_by(ApiApplication.id.desc()).limit(1)).scalar_one_or_none()


@router.get('/developer')
def developer(user: User = Depends(require_user), db: DB = Depends(get_db)):
    a = latest_application(db, user.id)
    keys = db.execute(select(ApiKey).where(ApiKey.user_id == user.id, ApiKey.revoked_at.is_(None)).order_by(ApiKey.id.desc())).scalars().all()
    return {'access': user.api_access, 'open': store.get(db, 'api_open') == '1', 'max_keys': MAX_KEYS,
            'application': {'status': a.status, 'created_at': iso(a.created_at), 'reviewed_at': iso(a.reviewed_at),
                            'note': a.review_note if a.status != 'pending' else None} if a else None,
            'keys': [key_json(k) for k in keys] if user.api_access == 'approved' else []}


class ApplyIn(BaseModel):
    company: str = ''
    website: str = ''
    use_case: str
    volume: str = ''
    contact: str = ''
    lang: str = 'en'


@router.post('/developer/apply')
def apply(body: ApplyIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('api-apply:user:%d' % user.id, 5, 86400)
    if store.get(db, 'api_open') != '1':
        raise HTTPException(403, 'api_closed')
    u = billing.lock(db, user.id)
    if u.api_access == 'suspended':
        raise HTTPException(403, 'api_suspended')
    if u.api_access in ('pending', 'approved'):
        raise HTTPException(409, 'already_applied')
    use_case = (body.use_case or '').replace('\r\n', '\n').strip()
    if len(use_case) < 20:
        raise HTTPException(400, 'use_case_short')
    if body.volume and body.volume not in VOLUMES:
        raise HTTPException(400, 'bad_request')
    a = ApiApplication(user_id=u.id, company=body.company.strip()[:160] or None, website=body.website.strip()[:255] or None,
                       use_case=use_case[:4000], volume=body.volume or None, contact=body.contact.strip()[:120] or None,
                       lang=mailer.lang_of(body.lang))
    a.user = u
    db.add(a)
    u.api_access = 'pending'
    if a.contact and not u.contact:
        u.contact = a.contact
    db.flush()
    mailer.notify_admin_api_application(db, a)
    notify.api_application(db, a)
    db.commit()
    mailer.kick()
    return developer(u, db)


def clean_ips(text):
    out = []
    for part in (text or '').replace('\n', ',').replace(' ', ',').split(','):
        part = part.strip()
        if not part:
            continue
        try:
            out.append(str(ipaddress.ip_network(part, strict=False)))
        except ValueError:
            raise HTTPException(400, 'bad_ip')
    if len(out) > 20:
        raise HTTPException(400, 'bad_ip')
    return ','.join(dict.fromkeys(out))


def hash_key(token):
    return hashlib.sha256(token.encode()).hexdigest()


class KeyIn(BaseModel):
    name: str
    scope: str = 'read'
    allowed_ips: str = ''
    password: str = ''          # required for 'trade' keys: a stolen browser session alone cannot mint a key that spends money


@router.post('/developer/keys')
def new_key(body: KeyIn, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('api-key:user:%d' % user.id, 10, 3600)
    u = billing.lock(db, user.id)
    if u.api_access != 'approved':
        raise HTTPException(403, 'api_not_approved')
    if body.scope not in ('read', 'trade', 'order', 'device', 'secret', 'hooks'):
        raise HTTPException(400, 'bad_request')
    if body.scope != 'read' and not check_password(u.password_hash, (body.password or '')[:256]):
        raise HTTPException(400, 'bad_password')
    name = body.name.strip()[:60]
    if not name:
        raise HTTPException(400, 'key_name')
    active = db.execute(select(func.count()).select_from(ApiKey).where(ApiKey.user_id == u.id, ApiKey.revoked_at.is_(None))).scalar_one()
    if active >= MAX_KEYS:
        raise HTTPException(409, 'too_many_keys')
    token = KEY_PREFIX + ''.join(secrets.choice(KEY_ALPHABET) for _ in range(40))
    k = ApiKey(user_id=u.id, name=name, prefix=token[:len(KEY_PREFIX) + 4], last4=token[-4:], key_hash=hash_key(token),
               scope=body.scope, allowed_ips=clean_ips(body.allowed_ips) or None)
    db.add(k)
    db.add(AuditLog(actor_id=u.id, action='api_key_create', target=u.email,
                    detail='%s %s… %s from %s' % (k.scope, k.prefix, k.allowed_ips or 'any IP', client_ip(request))))
    mailer.send_key_created(db, u, k, client_ip(request))
    db.commit()
    mailer.kick()
    return dict(key_json(k), key=token)


@router.post('/developer/keys/{key_id}/revoke')
def revoke_key(key_id: int, user: User = Depends(require_user), db: DB = Depends(get_db)):
    k = db.execute(select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id)).scalar_one_or_none()
    if not k:
        raise HTTPException(404, 'not_found')
    if not k.revoked_at:
        k.revoked_at = now()
        db.add(AuditLog(actor_id=user.id, action='api_key_revoke', target=user.email, detail='%s… (by the customer)' % k.prefix))
        db.commit()
    return {'ok': True}
