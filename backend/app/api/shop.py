"""Prices, stock, discount codes, orders, payment, devices and hosting requests."""
import logging
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from .. import discounts, epay, fulfill, mailer, pricing, ratelimit, store
from ..config import settings
from ..db import get_db
from ..models import AuditLog, Device, HostingRequest, Machine, Order, User, now, spec_key
from ..security import client_ip, current_user, require_user, unseal

router = APIRouter(prefix='/api')
log = logging.getLogger('macyun.shop')


def iso(dt):
    return dt.isoformat() if dt else None


@router.get('/config')
def config(db: DB = Depends(get_db)):
    return {'rate': str(store.rate(db)), 'methods': store.pay_methods(db), 'pay_ready': store.epay_ready(db) or settings.dev_mode,
            'dev': settings.dev_mode, 'preorder_hours': settings.preorder_hours, 'unpaid_minutes': settings.unpaid_minutes}


def stock_counts(db: DB):
    rows = db.execute(select(Machine.model, Machine.chip, Machine.cpu, Machine.gpu, Machine.memory_gb, Machine.storage_gb, func.count())
                      .where(Machine.status == 'available')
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


def priced(db: DB, s, user, kind='new', strict=False, lock=False):
    """Quote with the discount code applied. strict: an unusable code is an error instead of being ignored."""
    code_error = None
    d = None
    if discounts.normalize(s.code):
        try:
            d = discounts.find(db, s.code, user_id=user.id if user else None, model=s.model, months=s.months, kind=kind, lock=lock)
        except discounts.DiscountError as e:
            if strict:
                raise HTTPException(400, 'discount_' + e.code)
            code_error = e.code
    try:
        q = pricing.quote(s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb, s.months, s.ai, discounts.amount(d))
    except pricing.PriceError as e:
        raise HTTPException(400, e.code)
    return q, d, code_error


@router.post('/quote')
def quote(body: SpecIn, request: Request, db: DB = Depends(get_db), user: User | None = Depends(current_user)):
    if discounts.normalize(body.code):
        ratelimit.hit('quote:ip:' + client_ip(request), 60, 600)     # slows down guessing codes
    q, d, err = priced(db, body, user)
    rate = store.rate(db)
    key = spec_key(body.model, body.chip, body.cpu, body.gpu, body.memory_gb, body.storage_gb)
    return {'machine_monthly': q['machine_monthly'], 'rent': q['rent'], 'full': q['full'], 'ai_monthly': q['ai_monthly'],
            'discount': q['discount'], 'total': q['total'], 'rate': str(rate), 'total_cny': pricing.to_cny(q['total'], rate),
            'code': d.code if d else None, 'code_label': discounts.describe(d) if d else None, 'code_error': err,
            'promo': {'code': d.code, 'kind': d.kind, 'value': d.value, 'model': d.model, 'min_months': d.min_months} if d else None,
            'in_stock': key in stock_counts(db), 'preorder_hours': settings.preorder_hours}


def order_json(o: Order):
    j = {'no': o.no, 'kind': o.kind, 'status': o.status, 'model': o.model, 'chip': o.chip, 'cpu': o.cpu, 'gpu': o.gpu,
         'memory_gb': o.memory_gb, 'storage_gb': o.storage_gb, 'months': o.months,
         'ai': [{k: a.get(k) for k in ('provider', 'tier', 'brand', 'name', 'split', 'official', 'price', 'guard', 'guard_price')} for a in o.ai],
         'machine_monthly': o.machine_monthly, 'ai_monthly': o.ai_monthly, 'rent': o.rent, 'discount_code': o.discount_code,
         'discount': o.discount, 'total': o.total, 'rate': o.rate, 'total_cny': o.total_cny, 'pay_method': o.pay_method,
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
    if store.epay_ready(db):
        lang = mailer.site_dir(mailer.lang_of(o.lang))
        return epay.pay_url(store.get(db, 'epay_gateway'), store.get(db, 'epay_pid'), store.get(db, 'epay_key'),
                            method=o.pay_method, out_trade_no=o.no, name='macyun %s' % o.no, money_fen=o.total_cny,
                            notify_url=settings.site_url + '/api/pay/notify', return_url=settings.site_url + '/api/pay/return?l=' + lang,
                            sitename=store.get(db, 'site_name'))
    if settings.dev_mode:
        return None          # the order page shows a "simulate payment" button in development
    raise HTTPException(503, 'pay_unavailable')


class OrderIn(SpecIn):
    pay_method: str = 'alipay'
    contact: str = ''
    note: str = ''
    lang: str = 'en'


def create_order(db: DB, user: User, s, kind, pay_method, lang, contact='', note='', device=None):
    if pay_method not in store.pay_methods(db):
        raise HTTPException(400, 'bad_pay_method')
    unpaid = db.execute(select(func.count()).select_from(Order).where(Order.user_id == user.id, Order.status == 'unpaid')).scalar_one()
    if unpaid >= 5:
        raise HTTPException(429, 'too_many_unpaid')
    q, d, _ = priced(db, s, user, kind=kind, strict=True)
    rate = store.rate(db)
    o = Order(no=new_no(db), user_id=user.id, kind=kind, device_id=device.id if device else None, lang=mailer.lang_of(lang),
              model=s.model, chip=s.chip, cpu=s.cpu, gpu=s.gpu, memory_gb=s.memory_gb, storage_gb=s.storage_gb, months=s.months,
              ai=q['ai'], machine_monthly=q['machine_monthly'], ai_monthly=q['ai_monthly'], rent=q['rent'],
              discount_code=d.code if d else None, discount=q['discount'], total=q['total'], rate=str(rate),
              total_cny=pricing.to_cny(q['total'], rate), pay_method=pay_method,
              contact=(contact or '').strip()[:120] or None, note=(note or '').strip()[:1000] or None)
    o.user = user
    if device:
        o.device = device
    db.add(o)
    if o.contact:
        user.contact = o.contact
    db.flush()
    if o.total_cny == 0:                       # fully covered by a discount: nothing to pay
        fulfill.on_paid(db, o, 'FREE', {})
        return o, None
    return o, pay_link(db, o)


@router.post('/orders')
def place_order(body: OrderIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('order:user:%d' % user.id, 20, 3600)
    o, url = create_order(db, user, body, 'new', body.pay_method, body.lang, body.contact, body.note)
    db.commit()
    mailer.kick()
    return {'no': o.no, 'pay_url': url, 'status': o.status}


def my_order(db: DB, user: User, no: str, lock=False):
    q = select(Order).where(Order.no == no, Order.user_id == user.id)
    if lock:
        q = q.with_for_update()
    o = db.execute(q).scalar_one_or_none()
    if not o:
        raise HTTPException(404, 'not_found')
    return o


@router.get('/orders')
def list_orders(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc()).limit(200)).scalars().all()
    return {'orders': [order_json(o) for o in rows]}


@router.get('/orders/{no}')
def get_order(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    return order_json(my_order(db, user, no))


@router.post('/orders/{no}/pay')
def repay(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    o = my_order(db, user, no)
    if o.status != 'unpaid':
        raise HTTPException(409, 'not_unpaid')
    return {'no': o.no, 'pay_url': pay_link(db, o)}


@router.post('/orders/{no}/cancel')
def cancel(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    o = my_order(db, user, no, lock=True)
    if o.status != 'unpaid':
        raise HTTPException(409, 'not_unpaid')
    o.status = 'cancelled'
    db.commit()
    return order_json(o)


@router.post('/dev/pay/{no}')
def dev_pay(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Development only: behave as if the payment gateway confirmed the payment."""
    if not settings.dev_mode:
        raise HTTPException(404, 'not_found')
    o = my_order(db, user, no, lock=True)
    fulfill.on_paid(db, o, 'DEV-' + o.no, {'dev': True})
    db.commit()
    mailer.kick()
    return order_json(o)


# ---------- payment gateway callbacks ----------

def _settle(db: DB, params: dict):
    """Verify a gateway callback and mark the order paid. Returns (ok, order)."""
    key = store.get(db, 'epay_key')
    if not key or not epay.verify(params, key):
        log.warning('epay: bad signature %s', {k: v for k, v in params.items() if k != 'sign'})
        return False, None
    if str(params.get('pid')) != store.get(db, 'epay_pid') or params.get('trade_status') != 'TRADE_SUCCESS':
        return False, None
    o = db.execute(select(Order).where(Order.no == params.get('out_trade_no')).with_for_update()).scalar_one_or_none()
    if not o:
        return False, None
    try:
        paid = epay.fen(params.get('money'))
    except ValueError:
        return False, o
    if paid != o.total_cny:
        db.add(AuditLog(action='pay_mismatch', target=o.no, detail='paid %s, due %d fen' % (params.get('money'), o.total_cny)))
        db.commit()
        return False, o
    if o.status == 'cancelled' and not o.trade_no:
        o.status = 'unpaid'                   # paid after the 30-minute window: honour it
        db.add(AuditLog(action='late_payment', target=o.no))
    if o.status == 'unpaid':
        fulfill.on_paid(db, o, str(params.get('trade_no') or ''), {k: str(v) for k, v in params.items()})
    db.commit()
    mailer.kick()
    return True, o


async def _params(request: Request):
    params = dict(request.query_params)
    if request.method == 'POST':
        form = await request.form()
        params.update({k: v for k, v in form.items() if isinstance(v, str)})
    return params


@router.api_route('/pay/notify', methods=['GET', 'POST'])
async def notify(request: Request, db: DB = Depends(get_db)):
    ok, _ = _settle(db, await _params(request))
    return PlainTextResponse('success' if ok else 'fail')


@router.get('/pay/return')
async def back_from_gateway(request: Request, db: DB = Depends(get_db)):
    params = await _params(request)
    lang = params.get('l') if params.get('l') in [mailer.site_dir(l) for l in mailer.LANGS] else 'en'
    params.pop('l', None)
    _, o = _settle(db, params)
    no = o.no if o else (params.get('out_trade_no') or '')
    return RedirectResponse('/%s/orders/?no=%s' % (lang, no if no.isalnum() else ''), status_code=303)


# ---------- devices ----------

def device_json(d: Device):
    j = {'id': d.id, 'status': d.status, 'model': d.model, 'chip': d.chip, 'cpu': d.cpu, 'gpu': d.gpu, 'memory_gb': d.memory_gb,
         'storage_gb': d.storage_gb, 'starts_at': iso(d.starts_at), 'ends_at': iso(d.ends_at),
         'ai': [{k: a.get(k) for k in ('provider', 'tier', 'brand', 'name', 'split', 'official', 'guard', 'status')} for a in d.ai or []],
         'order_no': d.order.no if d.order else None}
    if d.status == 'pending' and d.order:
        j['deadline_at'] = iso(d.order.deadline_at)
    if d.status == 'active' and d.machine:
        m = d.machine
        j['access'] = {'ip': m.ip, 'ssh_user': m.ssh_user, 'ssh_password': unseal(m.ssh_password), 'uu_code': m.uu_code,
                       'uu_password': unseal(m.uu_password), 'sunlogin_id': m.sunlogin_id, 'sunlogin_code': unseal(m.sunlogin_code)}
    return j


@router.get('/devices')
def devices(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Device).where(Device.user_id == user.id, Device.status != 'released').order_by(Device.id.desc())).scalars().all()
    return {'devices': [device_json(d) for d in rows]}


class RenewIn(BaseModel):
    months: int = 1
    pay_method: str = 'alipay'
    code: str = ''
    lang: str = 'en'


@router.post('/devices/{device_id}/renew')
def renew(device_id: int, body: RenewIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('order:user:%d' % user.id, 20, 3600)
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == user.id)).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    if d.status not in ('active', 'expired') or not d.machine_id:
        raise HTTPException(409, 'cannot_renew')
    ai = {a['provider']: {'tier': a.get('tier'), 'guard': a.get('guard')} for a in d.ai or [] if a.get('tier')}
    s = SpecIn(model=d.model, chip=d.chip, cpu=d.cpu, gpu=d.gpu, memory_gb=d.memory_gb, storage_gb=d.storage_gb,
               months=body.months, ai=ai, code=body.code)
    o, url = create_order(db, user, s, 'renew', body.pay_method, body.lang, device=d)
    db.commit()
    mailer.kick()
    return {'no': o.no, 'pay_url': url, 'status': o.status}


# ---------- hosting requests ----------

class HostingIn(BaseModel):
    device_type: str
    spec: str = ''
    quantity: int = 1
    email: str
    contact: str = ''
    note: str = ''
    lang: str = 'en'


@router.post('/hosting')
def hosting(body: HostingIn, request: Request, db: DB = Depends(get_db), user: User | None = Depends(current_user)):
    from .auth import clean_email
    ratelimit.hit('hosting:ip:' + client_ip(request), 5, 3600)
    if body.device_type not in ('Mac mini', 'Mac Studio', 'desktop', 'other') or not 1 <= body.quantity <= 500:
        raise HTTPException(400, 'bad_request')
    r = HostingRequest(user_id=user.id if user else None, device_type=body.device_type, spec=body.spec.strip()[:2000] or None,
                       quantity=body.quantity, email=clean_email(body.email), contact=body.contact.strip()[:120] or None,
                       note=body.note.strip()[:4000] or None, lang=mailer.lang_of(body.lang))
    db.add(r)
    db.flush()
    mailer.notify_admin_hosting(db, r)
    db.commit()
    mailer.kick()
    return {'ok': True, 'id': r.id}
