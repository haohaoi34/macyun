"""The card shop: products with their face values and stock, placing and paying card orders, and showing the codes of
a delivered order to its owner."""
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DB, selectinload

from .. import cards, guest, mailer, payments, pricing, ratelimit, shoptext, store
from ..config import settings
from ..db import get_db
from ..models import CardOrder, CardProduct, CardSku, User
from ..security import client_ip, require_user

router = APIRouter(prefix='/api/cards')


def iso(dt):
    return dt.isoformat() if dt else None


def _err(e: cards.CardError):
    return HTTPException(e.status, e.code)


def _lang(code):
    return mailer.lang_of(code)


def sku_json(db, s: CardSku, c, lang):
    n = cards.free(c)
    st = cards.state(s, n)
    return {'id': s.id, 'label': cards.sku_label(s, lang), 'price': s.price, 'max_qty': max(1, s.max_qty), 'state': st,
            'left': n if st == 'in' and n <= max(s.low_stock, 5) else None, 'ship_hours': s.ship_hours}


def product_json(db, p: CardProduct, lang, c, full=False):
    """A product as the shop shows it in `lang`. full: everything its own page needs (options with stock, payment
    methods, selling points, the description as HTML, steps, notes, questions and answers)."""
    skus = [s for s in p.skus if s.active]
    rows = [sku_json(db, s, c.get(s.id), lang) for s in skus]
    states = {r['state'] for r in rows}
    texts = shoptext.by_lang(p)
    g = lambda f: shoptext.get(p, f, lang, texts)
    j = {'slug': p.slug, 'category': p.category, 'brand': p.brand, 'name': g('name'), 'region': g('region'),
         'intro': g('intro'), 'from': min((r['price'] for r in rows), default=None),
         'to': max((r['price'] for r in rows), default=None),
         'state': 'in' if 'in' in states else 'pre' if 'pre' in states else 'out',
         'featured': bool(p.featured), 'badge': p.badge if p.badge in dict(cards.BADGES) else None}
    if full:
        t = shoptext.content(p, lang)
        j.update(howto=t['howto'], highlights=t['highlights'], body_html=t['body_html'], notes=t['notes'], faq=t['faq'],
                 skus=rows, methods=cards.methods(db, p))
    return j


def for_sale(db):
    """Products on sale (with at least one option on sale), the featured ones (the main products) first."""
    ps = db.execute(select(CardProduct).where(CardProduct.active.is_(True)).options(selectinload(CardProduct.texts), selectinload(CardProduct.skus))
                    .order_by(CardProduct.featured.desc(), CardProduct.sort, CardProduct.brand, CardProduct.id)).scalars().all()
    return [p for p in ps if any(s.active for s in p.skus)]


def related(db, p: CardProduct, lang, limit=3):
    """Other products of the same brand, then the featured ones, for the end of a product page."""
    others = [q for q in for_sale(db) if q.id != p.id]
    pick = [q for q in others if q.brand == p.brand] + [q for q in others if q.brand != p.brand and q.featured]
    pick = pick[:limit]
    c = cards.counts(db, [s.id for q in pick for s in q.skus])
    return [product_json(db, q, lang, c) for q in pick]


def find(db, slug):
    """A product on sale by its address, or None."""
    p = db.execute(select(CardProduct).where(CardProduct.slug == slug[:64], CardProduct.active.is_(True))
                   .options(selectinload(CardProduct.texts), selectinload(CardProduct.skus))).scalar_one_or_none()
    return p if p is not None and any(s.active for s in p.skus) else None


@router.get('')
def catalog(lang: str = 'en', featured: int = 0, db: DB = Depends(get_db)):
    """The shop. featured=1: only the main products, for the home page."""
    lang = _lang(lang)
    ps = [p for p in for_sale(db) if p.featured or not featured]
    c = cards.counts(db, [s.id for p in ps for s in p.skus])
    return {'products': [product_json(db, p, lang, c) for p in ps]}


@router.get('/products/{slug}')
def product(slug: str, lang: str = 'en', db: DB = Depends(get_db)):
    lang = _lang(lang)
    p = find(db, slug)
    if p is None:
        raise HTTPException(404, 'not_found')
    j = product_json(db, p, lang, cards.counts(db, [s.id for s in p.skus]), full=True)
    j['related'] = related(db, p, lang)
    return j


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


class CardQuoteIn(BaseModel):
    sku_id: int
    qty: int = Field(1, ge=1, le=1000)
    pay_method: str = Field('balance', max_length=16)


class CardOrderIn(CardQuoteIn, payments.CheckoutAmount):
    lang: str = Field('en', max_length=16)


@router.post('/quote')
def quote(body: CardQuoteIn, db: DB = Depends(get_db)):
    sku = db.get(CardSku, body.sku_id)
    if sku is None or not sku.active or not sku.product.active:
        raise HTTPException(404, 'not_for_sale')
    if body.qty > max(1, sku.max_qty):
        raise HTTPException(400, 'bad_quantity')
    if body.pay_method not in cards.methods(db, sku.product):
        raise HTTPException(400, 'bad_pay_method')
    total = sku.price * body.qty
    return {'total': total, 'total_cny': pricing.to_cny(total, store.rate(db)) if body.pay_method == 'alipay' else 0}


@router.post('/orders')
def place(body: CardOrderIn, idempotency_key: str | None = Header(None), user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('cardorder:user:%d' % user.id, 30, 3600)
    user, key, fingerprint, local_no = payments.browser_intent(db, user, idempotency_key, body, 'card')
    if local_no:
        o = mine(db, user, local_no)
    else:
        sku = db.get(CardSku, body.sku_id)
        if sku is None:
            raise HTTPException(404, 'not_found')
        try:
            o, _ = cards.place(db, user, sku, body.qty, body.pay_method, body.lang, max_total=body.max_total,
                               expected_total_cny=body.expected_total_cny, open_checkout=False)
        except cards.CardError as e:
            raise _err(e) from e
        payments.record_intent(db, user, key, fingerprint, o.no)
    db.commit()
    url = payments.link(db, o) if o.status == 'unpaid' else None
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


def dev_pay(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Development only: behave as if the payment gateway confirmed the payment."""
    if not settings.dev_mode:
        raise HTTPException(404, 'not_found')
    o = mine(db, user, no, lock=True)
    cards.on_paid(db, o, 'DEV-' + o.no, {'dev': True})
    db.commit()
    mailer.kick()
    return order_json(o)


if settings.dev_mode:
    router.add_api_route('/orders/{no}/dev-pay', dev_pay, methods=['POST'])
