"""The card shop: products with their face values and stock, placing and paying card orders, and showing the codes of
a delivered order to its owner."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from .. import cards, guest, mailer, payments, ratelimit
from ..config import settings
from ..db import get_db
from ..models import CardOrder, CardProduct, CardSku, User
from ..security import client_ip, require_user

router = APIRouter(prefix='/api/cards')


def iso(dt):
    return dt.isoformat() if dt else None


def _err(e: cards.CardError):
    return HTTPException(e.status, e.code)


def _text(p, field, lang):
    """A product text in the customer's language: Chinese for zh-CN, English for every other language."""
    zh, en = getattr(p, field), getattr(p, field + '_en')
    return (zh or en or '') if lang == 'zh-CN' else (en or zh or '')


def _lang(code):
    return mailer.lang_of(code)


def sku_json(db, s: CardSku, c, lang):
    n = cards.free(c)
    st = cards.state(s, n)
    return {'id': s.id, 'label': cards.sku_label(s, lang), 'price': s.price, 'max_qty': max(1, s.max_qty), 'state': st,
            'left': n if st == 'in' and n <= max(s.low_stock, 5) else None, 'ship_hours': s.ship_hours}


def product_json(db, p: CardProduct, lang, c, full=False):
    skus = [s for s in p.skus if s.active]
    rows = [sku_json(db, s, c.get(s.id), lang) for s in skus]
    states = {r['state'] for r in rows}
    j = {'slug': p.slug, 'category': p.category, 'brand': p.brand, 'name': cards.product_name(p, lang), 'region': _text(p, 'region', lang),
         'intro': _text(p, 'intro', lang), 'from': min((r['price'] for r in rows), default=None),
         'state': 'in' if 'in' in states else 'pre' if 'pre' in states else 'out',
         'featured': bool(p.featured), 'badge': p.badge if p.badge in dict(cards.BADGES) else None}
    if full:
        j.update(howto=[x.strip() for x in _text(p, 'howto', lang).splitlines() if x.strip()], skus=rows,
                 methods=cards.methods(db, p))
    return j


def _for_sale(db):
    """Products on sale, the featured ones (the main products, shown on the home page) first."""
    return db.execute(select(CardProduct).where(CardProduct.active.is_(True))
                      .order_by(CardProduct.featured.desc(), CardProduct.sort, CardProduct.brand, CardProduct.id)).scalars().all()


@router.get('')
def catalog(lang: str = 'en', featured: int = 0, db: DB = Depends(get_db)):
    """The shop. featured=1: only the main products, for the home page."""
    lang = _lang(lang)
    ps = [p for p in _for_sale(db) if any(s.active for s in p.skus) and (p.featured or not featured)]
    c = cards.counts(db, [s.id for p in ps for s in p.skus])
    return {'products': [product_json(db, p, lang, c) for p in ps]}


@router.get('/products/{slug}')
def product(slug: str, lang: str = 'en', db: DB = Depends(get_db)):
    lang = _lang(lang)
    p = db.execute(select(CardProduct).where(CardProduct.slug == slug[:64], CardProduct.active.is_(True))).scalar_one_or_none()
    if p is None or not any(s.active for s in p.skus):
        raise HTTPException(404, 'not_found')
    return product_json(db, p, lang, cards.counts(db, [s.id for s in p.skus]), full=True)


def order_json(o: CardOrder, lang=None):
    """An order as its owner sees it, with the product named in the page's language (else the order's)."""
    lang = _lang(lang or o.lang)
    j = {'no': o.no, 'status': o.status, 'product': cards.order_name(o, lang), 'label': cards.order_label(o, lang), 'qty': o.qty, 'price': o.price,
         'total': o.total, 'rate': o.rate, 'total_cny': o.total_cny, 'pay_method': o.pay_method, 'created_at': iso(o.created_at),
         'paid_at': iso(o.paid_at), 'delivered_at': iso(o.delivered_at), 'deadline_at': iso(o.deadline_at),
         'revealed': o.revealed_at is not None, 'slug': o.sku.product.slug if o.sku and o.sku.product else None}
    if o.status == 'unpaid':
        j['pay_before'] = iso(o.created_at + timedelta(minutes=settings.unpaid_minutes))
    return j


class CardOrderIn(BaseModel):
    sku_id: int
    qty: int = Field(1, ge=1, le=1000)
    pay_method: str = Field('balance', max_length=16)
    lang: str = Field('en', max_length=16)


@router.post('/orders')
def place(body: CardOrderIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('cardorder:user:%d' % user.id, 30, 3600)
    sku = db.get(CardSku, body.sku_id)
    if sku is None:
        raise HTTPException(404, 'not_found')
    try:
        o, url = cards.place(db, user, sku, body.qty, body.pay_method, body.lang)
    except cards.CardError as e:
        db.rollback()
        raise _err(e)
    db.commit()
    mailer.kick()
    return {'no': o.no, 'pay_url': url, 'status': o.status}


def mine(db: DB, user: User, no: str, lock=False):
    q = select(CardOrder).where(CardOrder.no == no[:32], CardOrder.user_id == user.id, guest.shown(CardOrder))
    if lock:
        q = q.with_for_update()
    o = db.execute(q).scalar_one_or_none()
    if o is None:
        raise HTTPException(404, 'not_found')
    return o


@router.get('/orders')
def my_orders(lang: str = '', user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(CardOrder).where(CardOrder.user_id == user.id, guest.shown(CardOrder))
                      .order_by(CardOrder.id.desc()).limit(200)).scalars().all()
    return {'orders': [order_json(o, lang) for o in rows]}


@router.get('/orders/{no}')
def my_order(no: str, lang: str = '', user: User = Depends(require_user), db: DB = Depends(get_db)):
    return order_json(mine(db, user, no), lang)


@router.post('/orders/{no}/pay')
def repay(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    o = mine(db, user, no, lock=True)
    if o.status != 'unpaid' or o.pay_method == 'balance':
        raise HTTPException(409, 'not_unpaid')
    url = payments.link(db, o)
    db.commit()
    return {'no': o.no, 'pay_url': url}


@router.post('/orders/{no}/cancel')
def cancel(no: str, lang: str = '', user: User = Depends(require_user), db: DB = Depends(get_db)):
    o = mine(db, user, no, lock=True)
    try:
        cards.cancel(db, o)
    except cards.CardError as e:
        raise _err(e)
    db.commit()
    return order_json(o, lang)


@router.post('/orders/{no}/reveal')
def reveal(no: str, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """The codes of a delivered order. Every showing is logged; the first one is kept on the order."""
    ratelimit.hit('cardreveal:user:%d' % user.id, 60, 3600)
    o = mine(db, user, no, lock=True)
    try:
        codes = cards.reveal(db, o, client_ip(request))
    except cards.CardError as e:
        raise _err(e)
    db.commit()
    return {'no': o.no, 'codes': codes}


@router.post('/orders/{no}/dev-pay')
def dev_pay(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Development only: behave as if the payment gateway confirmed the payment."""
    if not settings.dev_mode:
        raise HTTPException(404, 'not_found')
    o = mine(db, user, no, lock=True)
    cards.on_paid(db, o, 'DEV-' + o.no, {'dev': True})
    db.commit()
    mailer.kick()
    return order_json(o)
