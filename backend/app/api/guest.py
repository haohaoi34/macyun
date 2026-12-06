"""Buying without an account (see app/guest.py): placing a Mac or card order with only an email, and following it
with the token the placing browser got, until the buyer signs up with that address and finds it in the account."""
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import Field
from sqlalchemy.orm import Session as DB

from .. import captcha, cards, fulfill, guest, mailer, payments, ratelimit
from ..config import settings
from ..db import get_db
from ..models import CardOrder, CardSku, Order, User
from ..security import client_ip, current_user
from .auth import clean_email
from .shop import OrderIn, create_order

router = APIRouter(prefix='/api/guest')


def iso(dt):
    return dt.isoformat() if dt else None


def _who(db: DB, request: Request, user, email, lang, captcha_token):
    """Checks every guest checkout makes; returns the account the order goes to."""
    if user is not None:
        raise HTTPException(409, 'signed_in')              # signed in: the normal checkout
    ip = ratelimit.ip_key(client_ip(request))
    ratelimit.hit('guest:ip:' + ip, 10, 3600)
    email = clean_email(email)
    ratelimit.hit('guest:mail:' + email, 6, 3600)
    captcha.check(db, request, captcha_token, 'guest')
    try:
        return guest.owner(db, email, mailer.lang_of(lang))
    except guest.GuestError as e:
        raise HTTPException(e.status, e.code)


class GuestOrderIn(OrderIn):
    email: str = Field(max_length=254)
    captcha: str = ''


def _checkout(db, order):
    """Return the order handle even when the provider is temporarily unavailable, so the buyer can resume payment."""
    db.commit()
    try:
        url = payments.link(db, order) if order.status == 'unpaid' else None
        db.commit()
    except HTTPException as error:
        db.rollback()
        if error.status_code != 503 or error.detail != 'pay_unavailable':
            raise
        url = None
    mailer.kick()
    return {'no': order.no, 'pay_url': url, 'status': order.status, 'token': guest.token(order.no)}


@router.post('/orders')
def place_mac(body: GuestOrderIn, request: Request, db: DB = Depends(get_db), user: User | None = Depends(current_user)):
    u = _who(db, request, user, body.email, body.lang, body.captcha)
    o, _ = create_order(db, u, body, 'new', body.pay_method, body.lang, body.contact, body.note, as_guest=True,
                        max_total=body.max_total, expected_total_cny=body.expected_total_cny, open_checkout=False)
    return _checkout(db, o)


class GuestCardIn(payments.CheckoutAmount):
    sku_id: int
    qty: int = Field(1, ge=1, le=1000)
    pay_method: str = Field('alipay', max_length=16)
    lang: str = Field('en', max_length=16)
    email: str = Field(max_length=254)
    contact: str = Field('', max_length=200)
    captcha: str = ''


@router.post('/cards')
def place_cards(body: GuestCardIn, request: Request, db: DB = Depends(get_db), user: User | None = Depends(current_user)):
    sku = db.get(CardSku, body.sku_id)
    if sku is None:
        raise HTTPException(404, 'not_found')
    u = _who(db, request, user, body.email, body.lang, body.captcha)
    try:
        o, _ = cards.place(db, u, sku, body.qty, body.pay_method, body.lang, as_guest=True, contact=body.contact,
                           max_total=body.max_total, expected_total_cny=body.expected_total_cny, open_checkout=False)
    except cards.CardError as e:
        db.rollback()
        raise HTTPException(e.status, e.code)
    return _checkout(db, o)


def _order(db: DB, no, token, lock=False):
    if not guest.token_ok(no[:32], (token or '')[:64]):
        raise HTTPException(404, 'not_found')
    o = guest.find(db, no, lock=lock)
    if o is None:
        raise HTTPException(404, 'not_found')
    return o


def status_json(o, lang):
    """What the buyer's browser may see before signing up: the order and where it stands, never codes or logins."""
    card = isinstance(o, CardOrder)
    j = {'no': o.no, 'kind': 'card' if card else 'mac', 'status': o.status, 'email': o.user.email, 'email_masked': guest.mask(o.user.email),
         'total': o.total, 'rate': o.rate, 'total_cny': o.total_cny, 'pay_method': o.pay_method,
         'created_at': iso(o.created_at), 'paid_at': iso(o.paid_at), 'delivered_at': iso(o.delivered_at), 'deadline_at': iso(o.deadline_at)}
    if card:
        j.update(product=cards.order_name(o, mailer.lang_of(lang or o.lang)), label=cards.order_label(o, mailer.lang_of(lang or o.lang)), qty=o.qty, price=o.price,
                 slug=o.sku.product.slug if o.sku and o.sku.product else None)
    else:
        j.update(model=o.model, chip=o.chip, cpu=o.cpu, gpu=o.gpu, memory_gb=o.memory_gb, storage_gb=o.storage_gb, months=o.months,
                 ai=[{k: a.get(k) for k in ('provider', 'tier', 'brand', 'name', 'split', 'official', 'guard')} for a in o.ai])
    if o.status == 'unpaid':
        j['pay_before'] = iso(o.created_at + timedelta(minutes=settings.unpaid_minutes))
    return j


@router.get('/orders/{no}')
def status(no: str, request: Request, lang: str = '', x_order_token: str = Header('', max_length=64), db: DB = Depends(get_db)):
    ratelimit.hit('guestview:ip:' + ratelimit.ip_key(client_ip(request)), 600, 3600)
    return status_json(_order(db, no, x_order_token), lang)


@router.post('/orders/{no}/pay')
def repay(no: str, x_order_token: str = Header('', max_length=64), db: DB = Depends(get_db)):
    o = _order(db, no, x_order_token, lock=True)
    if o.status != 'unpaid':
        raise HTTPException(409, 'not_unpaid')
    url = payments.link(db, o)
    db.commit()
    return {'no': o.no, 'pay_url': url}


@router.post('/orders/{no}/cancel')
def cancel(no: str, lang: str = '', x_order_token: str = Header('', max_length=64), db: DB = Depends(get_db)):
    o = _order(db, no, x_order_token, lock=True)
    if isinstance(o, CardOrder):
        try:
            cards.cancel(db, o)
        except cards.CardError as e:
            raise HTTPException(e.status, e.code)
    else:
        if o.status != 'unpaid':
            raise HTTPException(409, 'not_unpaid')
        o.status = 'cancelled'
    db.commit()
    return status_json(o, lang)


def dev_pay(no: str, lang: str = '', x_order_token: str = Header('', max_length=64), db: DB = Depends(get_db)):
    """Development only: behave as if the payment gateway confirmed the payment."""
    if not settings.dev_mode:
        raise HTTPException(404, 'not_found')
    o = _order(db, no, x_order_token, lock=True)
    if isinstance(o, CardOrder):
        cards.on_paid(db, o, 'DEV-' + o.no, {'dev': True})
    else:
        fulfill.on_paid(db, o, 'DEV-' + o.no, {'dev': True})
    db.commit()
    mailer.kick()
    return status_json(o, lang)


if settings.dev_mode:
    router.add_api_route('/orders/{no}/dev-pay', dev_pay, methods=['POST'])
