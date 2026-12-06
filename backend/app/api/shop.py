"""Prices, stock, discount codes, orders, payment, devices and hosting requests."""
import logging
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB
from starlette.concurrency import run_in_threadpool

from .. import billing, captcha, discounts, fleet, fulfill, guest, legal, mailer, payments, pricing, ratelimit, store
from ..config import settings
from ..db import get_db
from ..models import AuditLog, Device, HostingRequest, Machine, Order, TopUp, User, now, spec_key
from ..security import client_ip, current_user, require_user, unseal

router = APIRouter(prefix='/api')
log = logging.getLogger('macyun.shop')


def iso(dt):
    return dt.isoformat() if dt else None


@router.get('/config')
def config(db: DB = Depends(get_db)):
    return {'rate': str(store.rate(db)), 'methods': store.pay_methods(db), 'pay_ready': store.epay_ready(db) or settings.dev_mode,
            'dev': settings.dev_mode, 'preorder_hours': settings.preorder_hours, 'unpaid_minutes': settings.unpaid_minutes,
            'turnstile': captcha.site_key(db), 'terms_version': legal.terms_version()}


@router.get('/prices')
def prices(response: Response):
    """The price list in force (US cents per month), in the shape the website's scripts use. The pages carry the prices
    of the last build and replace them with these, so a price changed in the back office shows without a new build."""
    response.headers['Cache-Control'] = 'public, max-age=60'
    return dict(pricing.catalog(), hosting=pricing.hosting())


def stock_counts(db: DB):
    rows = db.execute(select(Machine.model, Machine.chip, Machine.cpu, Machine.gpu, Machine.memory_gb, Machine.storage_gb, func.count())
                      .where(fleet.deliverable(db))
                      .group_by(Machine.model, Machine.chip, Machine.cpu, Machine.gpu, Machine.memory_gb, Machine.storage_gb)).all()
    return {spec_key(*r[:6]): r[6] for r in rows}


@router.get('/stock')
def stock(db: DB = Depends(get_db)):
    """Configurations that can be delivered right after payment. Anything else is a pre-order."""
    return {'in_stock': sorted(stock_counts(db)), 'preorder_hours': settings.preorder_hours}


class SpecIn(BaseModel):
    model: str
    chip: str
    cpu: int
    gpu: int
    memory_gb: int
    storage_gb: int
    months: int = 1
    ai: dict = Field(default_factory=dict)
    code: str = ''


def priced(db: DB, s, user, kind='new', strict=False, lock=False, personal=True):
    """Quote with the discount code applied. strict: an unusable code is an error instead of being ignored.
    personal=False: without the customer's own discount (an order placed without signing in)."""
    code_error = None
    d = None
    if discounts.normalize(s.code):
        try:
            d = discounts.find(db, s.code, user_id=user.id if user else None, model=s.model, months=s.months, kind=kind, lock=lock,
                               as_guest=not personal)
        except discounts.DiscountError as e:
            if strict:
                raise HTTPException(400, 'discount_' + e.code)
            code_error = e.code
    rent_pct, ai_pct = user_discount(user) if personal else (0, 0)
    try:
        q = pricing.quote(s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb, s.months, s.ai, discounts.amount(d),
                          rent_pct=rent_pct, ai_pct=ai_pct)
    except pricing.PriceError as e:
        raise HTTPException(400, e.code)
    if d and q['discount_source'] != 'code':
        d = None                    # the customer's own discount took more off: the code is not used up
    return q, d, code_error


def user_discount(user):
    """(rent %, AI %) of the customer's own discount while it runs, else (0, 0)."""
    if not user or (user.discount_until and user.discount_until <= now()):
        return 0, 0
    return user.rent_discount_pct or 0, user.ai_discount_pct or 0


@router.post('/quote')
def quote(body: SpecIn, request: Request, db: DB = Depends(get_db), user: User | None = Depends(current_user)):
    if discounts.normalize(body.code):
        ratelimit.hit('quote:ip:' + ratelimit.ip_key(client_ip(request)), 60, 600)     # slows down guessing codes
    q, d, err = priced(db, body, user)
    rate = store.rate(db)
    key = spec_key(body.model, body.chip, body.cpu, body.gpu, body.memory_gb, body.storage_gb)
    return {'machine_monthly': q['machine_monthly'], 'rent': q['rent'], 'full': q['full'], 'ai_monthly': q['ai_monthly'],
            'discount': q['discount'], 'discount_source': q['discount_source'], 'ai_discount': q['ai_discount'],
            'total': q['total'], 'rate': str(rate), 'total_cny': pricing.to_cny(q['total'], rate),
            'code': d.code if d else None, 'code_label': discounts.describe(d) if d else None, 'code_error': err,
            'promo': {'code': d.code, 'kind': d.kind, 'value': d.value, 'model': d.model, 'min_months': d.min_months} if d else None,
            'in_stock': key in stock_counts(db), 'preorder_hours': settings.preorder_hours}


def order_json(o: Order):
    j = {'no': o.no, 'kind': o.kind, 'status': o.status, 'model': o.model, 'chip': o.chip, 'cpu': o.cpu, 'gpu': o.gpu,
         'memory_gb': o.memory_gb, 'storage_gb': o.storage_gb, 'months': o.months,
         'ai': [{k: a.get(k) for k in ('provider', 'tier', 'brand', 'name', 'split', 'official', 'price', 'guard', 'guard_price')} for a in o.ai],
         'machine_monthly': o.machine_monthly, 'ai_monthly': o.ai_monthly, 'rent': o.rent, 'discount_code': o.discount_code,
         'discount': o.discount, 'discount_source': o.discount_source, 'ai_discount': o.ai_discount or 0,
         'total': o.total, 'rate': o.rate, 'total_cny': o.total_cny, 'pay_method': o.pay_method,
         'created_at': iso(o.created_at), 'paid_at': iso(o.paid_at), 'delivered_at': iso(o.delivered_at),
         'deadline_at': iso(o.deadline_at), 'device_id': o.device_id, 'lang': o.lang}
    if o.status == 'unpaid':
        j['pay_before'] = iso(o.created_at + timedelta(minutes=settings.unpaid_minutes))
    return j


def new_no(db: DB):
    for _ in range(20):
        no = 'MB%s%06d' % (now().strftime('%Y%m%d'), secrets.randbelow(1000000))
        if not db.execute(select(Order.id).where(Order.no == no)).first():
            return no
    raise HTTPException(500, 'try_again')


def pay_link(db: DB, o: Order):
    return payments.link(db, o)


class OrderIn(SpecIn, payments.CheckoutAmount):
    pay_method: str = 'alipay'
    contact: str = ''
    note: str = ''
    lang: str = 'en'


def create_order(db: DB, user: User, s, kind, pay_method, lang, contact='', note='', device=None, api_key=None, idem=None,
                 allow_preorder=True, max_total=None, expected_total_cny=None, open_checkout=True, as_guest=False, reference=None):
    """Create an order and start its payment. pay_method 'balance' pays at once from the account balance and credit
    line; the others return a payment-gateway link. allow_preorder=False refuses (and rolls back) an order that would
    have to wait for stock. as_guest: placed without signing in, for the account of the email given (app/guest.py):
    no balance, no account checks, no personal discount, and only that address's guest orders count."""
    balance = pay_method == 'balance'
    if not balance and pay_method not in store.pay_methods(db):
        raise HTTPException(400, 'bad_pay_method')
    if as_guest:
        if balance:
            raise HTTPException(400, 'bad_pay_method')
        u = user
        if guest.unpaid(db, Order, u.id) >= guest.MAX_UNPAID:
            raise HTTPException(429, 'too_many_unpaid')
    else:
        u = billing.lock(db, user.id)           # one purchase at a time per customer: balance and debt checks stay exact
        if billing.overdue(db, u):
            raise HTTPException(402, 'account_overdue')
        if not balance:
            unpaid = db.execute(select(func.count()).select_from(Order).where(Order.user_id == u.id, Order.status == 'unpaid',
                                                                              Order.guest.is_(False))).scalar_one()
            if unpaid >= 5:
                raise HTTPException(429, 'too_many_unpaid')
    q, d, _ = priced(db, s, u, kind=kind, strict=True, lock=True, personal=not as_guest)
    if not allow_preorder and kind == 'new' and spec_key(s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb) not in stock_counts(db):
        raise HTTPException(409, 'out_of_stock')
    rate = store.rate(db)
    total_cny = pricing.to_cny(q['total'], rate) if pay_method == 'alipay' else 0
    payments.check_amount(q['total'], total_cny, max_total, expected_total_cny)
    o = Order(no=new_no(db), user_id=u.id, kind=kind, device_id=device.id if device else None, lang=mailer.lang_of(lang),
              model=s.model, chip=s.chip, cpu=s.cpu, gpu=s.gpu, memory_gb=s.memory_gb, storage_gb=s.storage_gb, months=s.months,
              ai=q['ai'], machine_monthly=q['machine_monthly'], ai_monthly=q['ai_monthly'], rent=q['rent'],
              discount_code=d.code if d else None, discount=q['discount'], discount_source=q['discount_source'],
              ai_discount=q['ai_discount'], total=q['total'], rate=str(rate),
              total_cny=total_cny, pay_method=pay_method,
              api_key_id=api_key.id if api_key else None,
              idempotency_key=idem, contact=(contact or '').strip()[:120] or None, note=(note or '').strip()[:1000] or None,
              guest=as_guest, reference=reference)
    o.user = u
    if device:
        o.device = device
    db.add(o)
    if o.contact and (not as_guest or u.status == 'guest'):     # a stranger's checkout never rewrites an account's contact
        u.contact = o.contact
    db.flush()
    url = None
    try:
        if o.total == 0:
            fulfill.on_paid(db, o, 'FREE', {})
        elif balance:
            billing.pay_with_balance(db, u, o)
        elif open_checkout:
            url = pay_link(db, o)
    except billing.BillingError as e:
        raise HTTPException(e.status, e.code) from e
    except fulfill.FulfillmentError as e:
        raise HTTPException(409, 'cannot_renew') from e
    if not allow_preorder and o.status == 'preorder':
        raise HTTPException(409, 'out_of_stock')   # the last machine went to someone else a moment ago: nothing is charged
    return o, url


@router.post('/orders')
def place_order(body: OrderIn, idempotency_key: str | None = Header(None), user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('order:user:%d' % user.id, 20, 3600)
    return _browser_order(db, user, body, 'new', idempotency_key)


def _browser_order(db, user, body, kind, idempotency_key, device=None):
    user, key, fingerprint, local_no = payments.browser_intent(db, user, idempotency_key, body, kind,
                                                                device.id if device else None)
    if local_no:
        o = my_order(db, user, local_no)
    else:
        s = body if device is None else _renew_spec(device, body)
        o, _ = create_order(db, user, s, kind, body.pay_method, body.lang, getattr(body, 'contact', ''),
                            getattr(body, 'note', ''), device=device, max_total=body.max_total,
                            expected_total_cny=body.expected_total_cny, open_checkout=False)
        payments.record_intent(db, user, key, fingerprint, o.no)
    db.commit()                                 # keep the original intent when the gateway times out
    url = pay_link(db, o) if o.status == 'unpaid' else None
    db.commit()
    mailer.kick()
    return {'no': o.no, 'pay_url': url, 'status': o.status}


def my_order(db: DB, user: User, no: str, lock=False):
    q = select(Order).where(Order.no == no, Order.user_id == user.id, guest.shown(Order))
    if lock:
        q = q.with_for_update()
    o = db.execute(q).scalar_one_or_none()
    if not o:
        raise HTTPException(404, 'not_found')
    return o


@router.get('/orders')
def list_orders(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Order).where(Order.user_id == user.id, guest.shown(Order)).order_by(Order.id.desc()).limit(200)).scalars().all()
    return {'orders': [order_json(o) for o in rows]}


@router.get('/orders/{no}')
def get_order(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    return order_json(my_order(db, user, no))


@router.post('/orders/{no}/pay')
def repay(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    o = my_order(db, user, no, lock=True)
    if o.status != 'unpaid' or o.pay_method == 'balance':
        raise HTTPException(409, 'not_unpaid')
    url = pay_link(db, o)
    db.commit()                                 # a new USDT checkout is remembered for the next click
    return {'no': o.no, 'pay_url': url}


@router.post('/orders/{no}/cancel')
def cancel(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    o = my_order(db, user, no, lock=True)
    if o.status != 'unpaid':
        raise HTTPException(409, 'not_unpaid')
    o.status = 'cancelled'
    db.commit()
    return order_json(o)


def dev_pay(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Development only: behave as if the payment gateway confirmed the payment."""
    if not settings.dev_mode:
        raise HTTPException(404, 'not_found')
    o = my_order(db, user, no, lock=True)
    fulfill.on_paid(db, o, 'DEV-' + o.no, {'dev': True})
    db.commit()
    mailer.kick()
    return order_json(o)


if settings.dev_mode:
    router.add_api_route('/dev/pay/{no}', dev_pay, methods=['POST'])


# ---------- payment gateway callbacks ----------

async def _params(request: Request):
    items = list(request.query_params.multi_items())
    if request.method == 'POST':
        form = await request.form()
        items.extend(form.multi_items())
    if len(items) > 32 or any(not isinstance(value, str) or len(value) > 1024 for _, value in items):
        return {}
    params = dict(items)
    if len(params) != len(items):
        return {}
    return params


def _lang(code):
    return code if code in [mailer.site_dir(l) for l in mailer.LANGS] else 'en'


def _back(lang, no, signed_in=True):
    """Where the customer lands after paying: the order page (Mac or card), or the balance tab for a top-up. Someone who
    is not signed in (a purchase without an account, or a phone's payment app that opened another browser) lands on the
    order status page, which explains how to see the order."""
    no = no if no.isalnum() else ''
    if not signed_in and not no.startswith('TU'):
        return RedirectResponse('/%s/order-status/?no=%s' % (lang, no), status_code=303)
    if no.startswith('TU'):
        return RedirectResponse('/%s/account/?tab=balance&topup=%s' % (lang, no), status_code=303)
    if no.startswith('CD'):
        return RedirectResponse('/%s/cards/order/?no=%s' % (lang, no), status_code=303)
    return RedirectResponse('/%s/orders/?no=%s' % (lang, no), status_code=303)


@router.get('/pay/notify', response_class=PlainTextResponse)
@router.post('/pay/notify', response_class=PlainTextResponse)
async def notify(request: Request, db: DB = Depends(get_db)):
    ok, _ = await run_in_threadpool(payments.settle_epay, db, await _params(request))
    return PlainTextResponse('success' if ok else 'fail')


@router.get('/pay/return')
def back_from_gateway(out_trade_no: str = '', l: str = 'en', user: User | None = Depends(current_user)):
    return _back(_lang(l), out_trade_no[:32], signed_in=user is not None)


@router.post('/pay/usdt/notify')
async def usdt_notify(request: Request, db: DB = Depends(get_db)):
    ok = await run_in_threadpool(payments.settle_usdt, db, await request.body())
    return PlainTextResponse('ok' if ok else 'fail', status_code=200 if ok else 400)


@router.get('/pay/usdt/return')
def back_from_usdt(no: str = '', l: str = 'en', user: User | None = Depends(current_user)):
    """The customer returns from the epusdt checkout. Nothing is settled here: only the signed callback pays."""
    return _back(_lang(l), no[:32], signed_in=user is not None)


# ---------- devices ----------

def live_of(d: Device):
    """How the customer's own Mac is doing right now (agent-managed machines, active rentals only): online, when it last
    reported, and its latest load. Nothing about the machine room or other customers."""
    m = d.machine
    if d.effective_status != 'active' or not m or not m.agent_token:
        return None
    from sqlalchemy.orm import object_session
    db = object_session(d)
    mt = m.metrics or {}
    on = fleet.online(m, fleet.offline_minutes(db) if db else 5)
    pick = lambda k: round(float(mt[k]), 1) if on and isinstance(mt.get(k), (int, float)) else None
    return {'online': on, 'seen_at': iso(m.agent_seen_at), 'cpu': pick('cpu'), 'mem': pick('mem'), 'disk': pick('disk') if mt.get('disk') is not None else None,
            'gpu': pick('gpu'), 'rx': int(mt['rx_bps']) if on and isinstance(mt.get('rx_bps'), (int, float)) else None,
            'tx': int(mt['tx_bps']) if on and isinstance(mt.get('tx_bps'), (int, float)) else None}


def device_json(d: Device):
    j = {'id': d.id, 'status': d.effective_status, 'model': d.model, 'chip': d.chip, 'cpu': d.cpu, 'gpu': d.gpu, 'memory_gb': d.memory_gb,
         'storage_gb': d.storage_gb, 'starts_at': iso(d.starts_at), 'ends_at': iso(d.ends_at),
         'ai': [{k: a.get(k) for k in ('provider', 'tier', 'brand', 'name', 'split', 'official', 'guard', 'status')} for a in d.ai or []],
         'order_no': d.order.no if d.order else None, 'auto_renew': bool(d.auto_renew), 'nickname': d.name}
    from .account import self_service
    j['self'] = self_service(d)
    j['live'] = live_of(d)
    if d.status == 'pending' and d.order:
        j['deadline_at'] = iso(d.order.deadline_at)
    if d.effective_status == 'active' and d.machine:
        m = d.machine
        j['access'] = {'ip': m.ip, 'ssh_user': m.ssh_user, 'ssh_password': unseal(m.ssh_password), 'uu_code': m.uu_code,
                       'uu_password': unseal(m.uu_password), 'sunlogin_id': m.sunlogin_id, 'sunlogin_code': unseal(m.sunlogin_code)}
    return j


@router.get('/devices')
def devices(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Device).where(Device.user_id == user.id, Device.status != 'released').order_by(Device.id.desc())).scalars().all()
    return {'devices': [device_json(d) for d in rows]}


class RenewQuoteIn(BaseModel):
    months: int = 1
    code: str = ''


class RenewIn(RenewQuoteIn, payments.CheckoutAmount):
    pay_method: str = 'alipay'
    lang: str = 'en'


def _renew_device(db, user, device_id):
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == user.id)).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    return d


def _renew_spec(d, body):
    if d.status not in ('active', 'expired') or not d.machine_id:
        raise HTTPException(409, 'cannot_renew')
    ai = {a['provider']: {'tier': a.get('tier'), 'guard': a.get('guard')} for a in d.ai or [] if a.get('tier')}
    return SpecIn(model=d.model, chip=d.chip, cpu=d.cpu, gpu=d.gpu, memory_gb=d.memory_gb, storage_gb=d.storage_gb,
                  months=body.months, ai=ai, code=body.code)


@router.post('/devices/{device_id}/renew/quote')
def renewal_quote(device_id: int, body: RenewQuoteIn, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    if discounts.normalize(body.code):
        ratelimit.hit('quote:ip:' + ratelimit.ip_key(client_ip(request)), 60, 600)
    s = _renew_spec(_renew_device(db, user, device_id), body)
    q, _, _ = priced(db, s, user, kind='renew', strict=True)
    rate = store.rate(db)
    return {'total': q['total'], 'total_cny': pricing.to_cny(q['total'], rate), 'rate': str(rate)}


@router.post('/devices/{device_id}/renew')
def renew(device_id: int, body: RenewIn, idempotency_key: str | None = Header(None), user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('order:user:%d' % user.id, 20, 3600)
    return _browser_order(db, user, body, 'renew', idempotency_key, _renew_device(db, user, device_id))


class AutoRenewIn(BaseModel):
    enabled: bool


@router.post('/devices/{device_id}/auto-renew')
def set_auto_renew(device_id: int, body: AutoRenewIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Renew this rental for one month from the account balance two days before it ends."""
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == user.id)).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    if d.status not in ('active', 'expired'):
        raise HTTPException(409, 'cannot_renew')
    d.auto_renew = body.enabled
    d.auto_renew_tried = None
    db.add(AuditLog(actor_id=user.id, action='auto_renew_on' if body.enabled else 'auto_renew_off', target='device:%d' % d.id))
    db.commit()
    return device_json(d)


# ---------- hosting requests ----------

class HostingIn(BaseModel):
    device_type: str
    spec: str = ''
    quantity: int = 1
    email: str
    contact: str = ''
    note: str = ''
    lang: str = 'en'
    captcha: str = ''


@router.post('/hosting')
def hosting(body: HostingIn, request: Request, db: DB = Depends(get_db), user: User | None = Depends(current_user)):
    from .auth import clean_email
    ratelimit.hit('hosting:ip:' + ratelimit.ip_key(client_ip(request)), 5, 3600)
    captcha.check(db, request, body.captcha, 'hosting')
    if body.device_type not in ('Mac mini', 'Mac Studio', 'desktop', 'other') or not 1 <= body.quantity <= 500:
        raise HTTPException(400, 'bad_request')
    r = HostingRequest(user_id=user.id if user else None, device_type=body.device_type, spec=body.spec.strip()[:2000] or None,
                       quantity=body.quantity, email=clean_email(body.email), contact=body.contact.strip()[:120] or None,
                       note=body.note.strip()[:4000] or None, lang=mailer.lang_of(body.lang))
    db.add(r)
    db.flush()
    mailer.notify_admin_hosting(db, r)
    mailer.send_hosting_received(db, r, user)
    db.commit()
    mailer.kick()
    return {'ok': True, 'id': r.id}
