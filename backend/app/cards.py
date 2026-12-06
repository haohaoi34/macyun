"""Digital cards (gift cards, game cards) sold with automatic delivery.

Stock is a pile of encrypted card codes per face value (CardSku). An order for cards that are in stock holds them while
the customer pays; the payment delivers them at once. Without stock the customer can still buy (pre-sale): the paid
order waits as a pre-order, and every import of codes hands them out to the waiting orders, oldest payment first, each
order complete or not at all. A waiting order is never overtaken: cards that are free while someone waits are kept for
them, not held for new orders.

Codes are never sent by email. The customer opens the order page and shows them; the first time is recorded, because a
card that was shown cannot simply go back on sale."""
import hashlib
import hmac
import secrets
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from . import billing, guest, mailer, notify, optlabel, pricing, store
from .config import settings
from .models import AuditLog, CardBatch, CardCode, CardOrder, CardProduct, CardSku, User, now
from .security import seal, unseal

MAX_IMPORT = 5000            # codes in one import
MAX_CODE = 500               # characters in one code (a card number and a PIN on one line fit easily)
NEW_ACCOUNT = timedelta(days=3)
MAX_UNPAID = 5
BADGES = (('new', '新品'), ('hot', '热卖'), ('sale', '特惠'), ('pick', '推荐'))      # the label on a product's tile


class CardError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


# ---------- names in the customer's language ----------

def zh(lang):
    return lang == 'zh-CN'


def product_name(p, lang):
    return p.name if zh(lang) else p.name_en


def order_name(o, lang):
    return o.product_name if zh(lang) else o.product_name_en


def sku_label(s, lang):
    """An option's name in the page's language (see optlabel)."""
    return optlabel.label(s.label, s.label_en, lang)


def order_label(o, lang):
    return optlabel.label(o.sku_label, o.sku_label_en, lang)


def item(o, lang):
    """"Claude Pro 1 month × 2" in the customer's language."""
    return '%s %s × %d' % (order_name(o, lang), order_label(o, lang), o.qty)


# ---------- stock ----------

def fingerprint(code):
    """A keyed hash of a card code: finds duplicates without keeping the code in the clear."""
    return hmac.new(settings.secret_key.encode(), b'card:' + code.encode(), hashlib.sha256).hexdigest()


def parse(text):
    """One card per line. Blank lines go, surrounding spaces go, repeats inside the paste count once.
    Returns (codes, too_long)."""
    out, seen, too_long = [], set(), 0
    for line in (text or '').splitlines():
        c = line.strip().strip('﻿')
        if not c:
            continue
        if len(c) > MAX_CODE:
            too_long += 1
            continue
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out, too_long


def counts(db: DB, sku_ids=None):
    """{sku_id: {'available': n, 'held': n, 'sold': n, 'void': n, 'waiting': cards that paid pre-orders need}}."""
    q = select(CardCode.sku_id, CardCode.status, func.count()).group_by(CardCode.sku_id, CardCode.status)
    w = select(CardOrder.sku_id, func.coalesce(func.sum(CardOrder.qty), 0), func.count()).where(CardOrder.status == 'preorder').group_by(CardOrder.sku_id)
    if sku_ids is not None:
        q = q.where(CardCode.sku_id.in_(list(sku_ids)))
        w = w.where(CardOrder.sku_id.in_(list(sku_ids)))
    out = {}
    blank = lambda: {'available': 0, 'held': 0, 'sold': 0, 'void': 0, 'waiting': 0, 'waiting_orders': 0}
    for sid, status, n in db.execute(q):
        out.setdefault(sid, blank())[status] = n
    for sid, need, n in db.execute(w):
        c = out.setdefault(sid, blank())
        c['waiting'], c['waiting_orders'] = int(need), n
    return out


def free(c):
    """Cards a new order may take: what is on the shelf minus what the waiting pre-orders need."""
    return max(0, c['available'] - c['waiting']) if c else 0


def free_of(db: DB, sku: CardSku):
    return free(counts(db, [sku.id]).get(sku.id))


def state(sku: CardSku, n):
    """in: delivered at once · pre: sold as a pre-order · out: not for sale now."""
    return 'in' if n > 0 else 'pre' if sku.preorder else 'out'


def methods(db: DB, product: CardProduct):
    """Payment methods for this product: the shop's switched-on gateways plus the balance, narrowed by the product."""
    allowed = store.pay_methods(db) + ['balance']
    if product.pay_methods:
        pick = [m.strip() for m in product.pay_methods.split(',') if m.strip()]
        allowed = [m for m in allowed if m in pick]
    return allowed


def import_codes(db: DB, sku: CardSku, text, cost, note, actor):
    """Add codes to a face value. Returns (batch or None, added, duplicates, too_long, pre-orders delivered)."""
    codes, too_long = parse(text)
    if len(codes) > MAX_IMPORT:
        raise CardError('too_many')
    fps = {fingerprint(c): c for c in codes}
    have = set()
    keys = list(fps)
    for i in range(0, len(keys), 1000):
        have.update(db.execute(select(CardCode.fingerprint).where(CardCode.fingerprint.in_(keys[i:i + 1000]))).scalars())
    fresh = [(fp, c) for fp, c in fps.items() if fp not in have]
    if not fresh:
        return None, 0, len(fps), too_long, 0
    batch = CardBatch(sku_id=sku.id, count=len(fresh), cost=max(0, int(cost or 0)), note=(note or '').strip()[:500] or None,
                      actor_id=actor.id if actor else None)
    db.add(batch)
    db.flush()
    for fp, c in fresh:
        db.add(CardCode(sku_id=sku.id, batch_id=batch.id, secret=seal(c), fingerprint=fp, status='available'))
    db.flush()
    delivered = fill(db, sku)
    if free_of(db, sku) > sku.low_stock:
        sku.low_alerted = False
    return batch, len(fresh), len(fps) - len(fresh), too_long, delivered


def _take(db: DB, sku_id, n):
    """n available codes of a face value, locked, oldest first; fewer when the shelf has fewer."""
    return db.execute(select(CardCode).where(CardCode.sku_id == sku_id, CardCode.status == 'available')
                      .order_by(CardCode.id).limit(n).with_for_update(skip_locked=True)).scalars().all()


def _release(codes):
    for c in codes:
        c.status, c.order_id, c.held_until, c.sold_at = 'available', None, None, None


def _held(db: DB, o: CardOrder):
    return db.execute(select(CardCode).where(CardCode.order_id == o.id, CardCode.status == 'held').with_for_update()).scalars().all()


def check_low(db: DB, sku: CardSku):
    n = free_of(db, sku)
    if n <= sku.low_stock and not sku.low_alerted:
        sku.low_alerted = True
        p = sku.product
        notify.alert(db, '<b>点卡库存不足</b>\n%s · %s\n可售 %d 张（提醒线 %d 张）%s\n%s' % (
            notify.e(p.name), notify.e(sku.label), n, sku.low_stock, '，之后的订单会转为预定' if sku.preorder and n == 0 else '',
            notify._link('cards/stock?sku=%d' % sku.id, '去补货')))


# ---------- orders ----------

def new_no(db: DB):
    for _ in range(20):
        no = 'CD%s%06d' % (now().strftime('%Y%m%d'), secrets.randbelow(1000000))
        if not db.execute(select(CardOrder.id).where(CardOrder.no == no)).first():
            return no
    raise CardError('try_again', 500)


def _spent(db: DB, user_id, product_id, since, guest_only=False):
    q = (select(func.coalesce(func.sum(CardOrder.total), 0)).join(CardSku, CardSku.id == CardOrder.sku_id)
         .where(CardOrder.user_id == user_id, CardSku.product_id == product_id, CardOrder.created_at >= since,
                CardOrder.status.in_(('unpaid', 'preorder', 'delivered'))))
    if guest_only:
        q = q.where(CardOrder.guest.is_(True))
    else:                                         # a stranger's unpaid guest order never uses up an account's limit
        q = q.where(guest.shown(CardOrder))
    return db.execute(q).scalar_one()


def check_purchase(db: DB, u: User, sku: CardSku, qty, pay_method, as_guest=False, allow_preorder=True):
    """Check the same account, product and stock rules for a purchase or a preview without writing any rows."""
    p = sku.product
    if not (p.active and sku.active):
        raise CardError('not_for_sale', 404)
    if not isinstance(qty, int) or qty < 1 or qty > max(1, sku.max_qty):
        raise CardError('bad_quantity')
    if pay_method not in methods(db, p) or (as_guest and pay_method == 'balance'):
        raise CardError('bad_pay_method')
    if not as_guest and billing.overdue(db, u):
        raise CardError('account_overdue', 402)
    n = free_of(db, sku)
    if n < qty and not (allow_preorder and sku.preorder):
        raise CardError('out_of_stock', 409)
    total = sku.price * qty
    limit = p.daily_limit
    if p.new_user_limit and (as_guest or (u.created_at and u.created_at > now() - NEW_ACCOUNT)):
        limit = min(limit, p.new_user_limit) if limit else p.new_user_limit
    if limit and _spent(db, u.id, p.id, now() - timedelta(hours=24), guest_only=as_guest) + total > limit:
        raise CardError('over_limit', 429)
    if as_guest:
        if guest.unpaid(db, CardOrder, u.id) >= guest.MAX_UNPAID:
            raise CardError('too_many_unpaid', 429)
    elif pay_method != 'balance':
        unpaid = db.execute(select(func.count()).select_from(CardOrder).where(CardOrder.user_id == u.id, CardOrder.status == 'unpaid',
                                                                              CardOrder.guest.is_(False))).scalar_one()
        if unpaid >= MAX_UNPAID:
            raise CardError('too_many_unpaid', 429)
    elif u.balance < total:                       # cards are paid from money on the account, never from the credit line
        raise CardError('insufficient_funds', 402)
    return n, total


def place(db: DB, user: User, sku: CardSku, qty, pay_method, lang, as_guest=False, contact='',
          max_total=None, expected_total_cny=None, open_checkout=True, allow_preorder=True, reference=None):
    """Create a card order. Signed-in customers reserve stock until payment, guest checkouts reserve it at payment.
    Balance orders debit and deliver inside this transaction. Returns (order, checkout link or None)."""
    from . import payments
    u = user if as_guest else billing.lock(db, user.id)
    n, total = check_purchase(db, u, sku, qty, pay_method, as_guest=as_guest, allow_preorder=allow_preorder)
    p = sku.product
    rate = store.rate(db)
    total_cny = pricing.to_cny(total, rate) if pay_method == 'alipay' else 0
    payments.check_amount(total, total_cny, max_total, expected_total_cny)
    o = CardOrder(no=new_no(db), user_id=u.id, sku_id=sku.id, product_name=p.name, product_name_en=p.name_en, sku_label=sku.label,
                  sku_label_en=sku.label_en,
                  qty=qty, price=sku.price, total=total, rate=str(rate), total_cny=total_cny,
                  lang=mailer.lang_of(lang), pay_method=pay_method, guest=as_guest, contact=(contact or '').strip()[:120] or None,
                  reference=reference)
    o.user, o.sku = u, sku
    db.add(o)
    if o.contact and u.status == 'guest':
        u.contact = o.contact
    db.flush()
    if n >= qty and not as_guest:                 # guest orders hold nothing: they take free cards when paid
        codes = _take(db, sku.id, qty)
        if len(codes) == qty:
            until = now() + timedelta(minutes=settings.unpaid_minutes)
            for c in codes:
                c.status, c.order_id, c.held_until = 'held', o.id, until
        elif not (allow_preorder and sku.preorder):
            raise CardError('out_of_stock', 409)
    if pay_method == 'balance':
        t = billing.post(db, u, 'charge', -total, card_order=o)
        on_paid(db, o, 'BAL-%d' % t.id, {'balance_txn': t.id, 'balance_after': t.balance_after})
        return o, None
    return o, payments.link(db, o) if open_checkout else None


def on_paid(db: DB, o: CardOrder, trade_no, raw):
    """The payment is confirmed (once per order; the caller holds the order's row lock). Held cards are delivered;
    otherwise the order waits as a pre-order and gets cards as soon as there are some for it."""
    if o.status != 'unpaid':
        return False
    o.paid_at = now()
    o.trade_no = trade_no
    o.pay_raw = raw
    from . import receipts
    receipts.issue_card(db, o)
    sku = o.sku
    held = _held(db, o)
    if len(held) < o.qty:
        # Nothing (or not enough) was held: a guest order, an order placed while out of stock, or a hold that ran out.
        # Free cards (none of them owed to a waiting pre-order) are taken now.
        _release(held)
        held = []
        db.flush()                                # the shelf count below must see what was just released
        if free_of(db, sku) >= o.qty:
            held = _take(db, sku.id, o.qty)
            if len(held) < o.qty:
                _release(held)
                held = []
    if len(held) == o.qty:
        deliver(db, o, held)
    else:
        o.status = 'preorder'
        o.deadline_at = o.paid_at + timedelta(hours=max(1, sku.ship_hours))
        db.flush()
        fill(db, sku)
        if o.status == 'preorder':
            mailer.send_card_preorder(o)
    notify.card_paid(o)
    check_low(db, sku)
    return True


def deliver(db: DB, o: CardOrder, codes):
    was_pre = o.status == 'preorder'
    t = now()
    for c in codes:
        c.status, c.order_id, c.held_until, c.sold_at = 'sold', o.id, None, t
    o.cost = sum((c.batch.cost or 0) for c in codes)
    o.status = 'delivered'
    o.delivered_at = t
    db.flush()
    from . import webhooks
    webhooks.emit(db, o.user_id, 'shop_order.delivered', webhooks.shop_order_data(o))
    mailer.send_card_delivered(o, preorder=was_pre)
    if was_pre:
        notify.card_filled(o)


def fill(db: DB, sku: CardSku):
    """Give free cards to the waiting pre-orders of this face value, oldest payment first. An order gets all its cards
    or waits; nobody behind it is served first. Returns how many orders were delivered."""
    rows = db.execute(select(CardOrder).where(CardOrder.sku_id == sku.id, CardOrder.status == 'preorder')
                      .order_by(CardOrder.paid_at, CardOrder.id).with_for_update()).scalars().all()
    n = 0
    for o in rows:
        codes = _take(db, sku.id, o.qty)
        if len(codes) < o.qty:
            break
        deliver(db, o, codes)
        n += 1
    return n


def cancel(db: DB, o: CardOrder):
    """An unpaid order is given up (by the customer or after UNPAID_MINUTES): its held cards go back on the shelf."""
    if o.status != 'unpaid':
        raise CardError('not_unpaid', 409)
    o.status = 'cancelled'
    held = _held(db, o)
    _release(held)
    if held:
        db.flush()
        fill(db, o.sku)


def cancel_stale(db: DB):
    """Unpaid card orders older than UNPAID_MINUTES are cancelled; cards still held by any cancelled order go back."""
    cutoff = now() - timedelta(minutes=settings.unpaid_minutes)
    rows = db.execute(select(CardOrder).where(CardOrder.status == 'unpaid', CardOrder.created_at < cutoff).with_for_update(skip_locked=True)).scalars().all()
    for o in rows:
        cancel(db, o)
    stray = db.execute(select(CardCode).join(CardOrder, CardOrder.id == CardCode.order_id)
                       .where(CardCode.status == 'held', CardOrder.status.notin_(('unpaid',))).with_for_update(of=CardCode, skip_locked=True)).scalars().all()
    skus = {c.sku_id for c in stray}
    _release(stray)
    if skus:
        db.flush()
        for sku in db.execute(select(CardSku).where(CardSku.id.in_(skus))).scalars():
            fill(db, sku)
    return len(rows)


def warn_late(db: DB):
    """Pre-orders past their promised delivery time: one Telegram alert each."""
    rows = db.execute(select(CardOrder).where(CardOrder.status == 'preorder', CardOrder.deadline_at < now(), CardOrder.alerted.is_(False))).scalars().all()
    for o in rows:
        o.alerted = True
        notify.alert(db, '<b>点卡预定已超过承诺发货时间</b>\n订单号：<code>%s</code>\n商品：%s\n付款时间：%s\n请尽快补货，或在后台给客户退款。\n%s' % (
            notify.e(o.no), notify.e(item(o, 'zh-CN')), notify._time(o.paid_at), notify._link('cards/orders/' + o.no, '去处理')))
    return len(rows)


def reveal(db: DB, o: CardOrder, ip=''):
    """The codes of a delivered order, for its owner. The first time is recorded."""
    if o.status != 'delivered':
        raise CardError('not_delivered', 409)
    if o.revealed_at is None:
        o.revealed_at = now()
    db.add(AuditLog(actor_id=o.user_id, action='card_reveal', target=o.no, detail=('IP %s' % ip)[:200]))
    return [unseal(c.secret) for c in o.codes]


# ---------- back office ----------

def secrets_of(o: CardOrder):
    return [(c, unseal(c.secret)) for c in o.codes]


def refund(db: DB, o: CardOrder, actor, to_balance, ref='', note=''):
    """Full refund of a paid card order. Cards the customer never showed go back on sale; shown cards are voided."""
    if o.status not in ('preorder', 'delivered'):
        raise CardError('not_refundable', 409)
    amount = o.total - (o.refund_amount or 0)
    back = 0
    if o.status == 'delivered':
        codes = db.execute(select(CardCode).where(CardCode.order_id == o.id, CardCode.status == 'sold').with_for_update()).scalars().all()
        if o.revealed_at is None:
            _release(codes)
            back = len(codes)
        else:
            for c in codes:
                c.status, c.void_reason = 'void', '订单 %s 退款（客户已查看过卡密）' % o.no
    o.status = 'refunded'
    o.refund_amount = (o.refund_amount or 0) + amount
    o.refund_ref = ('余额' if to_balance else (ref or '').strip()[:120]) or None
    if to_balance and amount > 0:
        u = billing.lock(db, o.user_id)
        billing.post(db, u, 'refund', amount, card_order=o, actor=actor, note=note or None)
    db.flush()
    if back:
        fill(db, o.sku)
    mailer.send_card_refunded(o, amount, to_balance)
    return amount, back


def replace(db: DB, o: CardOrder, code_id, reason):
    """Swap one delivered card that does not work for a new one from the shelf; the old card is voided."""
    if o.status != 'delivered':
        raise CardError('not_delivered', 409)
    old = db.execute(select(CardCode).where(CardCode.id == code_id, CardCode.order_id == o.id, CardCode.status == 'sold').with_for_update()).scalar_one_or_none()
    if old is None:
        raise CardError('not_found', 404)
    new = _take(db, o.sku_id, 1)
    if not new:
        raise CardError('no_stock', 409)
    new = new[0]
    old.status, old.void_reason = 'void', ('换卡：%s' % (reason or '客户反馈无效'))[:200]
    new.status, new.order_id, new.sold_at = 'sold', o.id, now()
    o.cost = (o.cost or 0) + (new.batch.cost or 0)
    db.flush()
    db.expire(o, ['codes'])
    mailer.send_card_replaced(o)
    check_low(db, o.sku)
    return new


def void_batch(db: DB, batch: CardBatch, reason):
    """Take the unsold cards of an import off sale (a wrong batch, cards the supplier recalled)."""
    rows = db.execute(select(CardCode).where(CardCode.batch_id == batch.id, CardCode.status == 'available').with_for_update()).scalars().all()
    for c in rows:
        c.status, c.void_reason = 'void', (reason or '整批作废')[:200]
    return len(rows)


def sales(db: DB, since):
    """Paid card sales since a moment (US cents): every paid order counts as revenue; margin is over the delivered
    orders only, whose cards and their cost are known."""
    paid = (CardOrder.paid_at >= since, CardOrder.status.in_(('preorder', 'delivered')))
    n, rev = db.execute(select(func.count(), func.coalesce(func.sum(CardOrder.total), 0)).where(*paid)).one()
    drev, cost = db.execute(select(func.coalesce(func.sum(CardOrder.total), 0), func.coalesce(func.sum(CardOrder.cost), 0))
                            .where(*paid, CardOrder.status == 'delivered')).one()
    return {'orders': n, 'revenue': int(rev), 'cost': int(cost), 'margin': int(drev) - int(cost)}
