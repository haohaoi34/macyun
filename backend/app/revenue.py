"""Money figures for the back office, all in US cents (prices are in US dollars; Alipay, USDT and balance payments
all count), net of refunds: an order counts for total − refund_amount.

An order's payment is split into machine rent and AI subscriptions in proportion to its parts:
    rent share = net × (rent − discount) ÷ total
and it is credited to the Mac it paid for (orders.machine_id, set on delivery and renewal; older orders fall back to
the machine their rental is on now). Fully refunded orders count for nothing. Months follow Beijing time.

Card sales (card orders, net of refunds) are the third part of every total: total = rent + ai + cards. They belong to
no machine, so the per-machine and per-model figures leave them out."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session as DB

from .models import CardOrder, Device, Order

PAID = ('preorder', 'delivered')
CST = timezone(timedelta(hours=8))


def _net():
    return Order.total - func.coalesce(Order.refund_amount, 0)


def _rent_share():
    return case((Order.total > 0, (_net() * (Order.rent - Order.discount)) // Order.total), else_=0)


def _machine():
    return func.coalesce(Order.machine_id, Device.machine_id)


def _paid(stmt, since=None, until=None):
    stmt = stmt.select_from(Order).outerjoin(Device, Order.device_id == Device.id).where(Order.status.in_(PAID), Order.paid_at.is_not(None))
    if since is not None:
        stmt = stmt.where(Order.paid_at >= since)
    if until is not None:
        stmt = stmt.where(Order.paid_at < until)
    return stmt


def _card_net():
    return CardOrder.total - func.coalesce(CardOrder.refund_amount, 0)


def _cards_paid(stmt, since=None, until=None):
    stmt = stmt.select_from(CardOrder).where(CardOrder.status.in_(PAID), CardOrder.paid_at.is_not(None))
    if since is not None:
        stmt = stmt.where(CardOrder.paid_at >= since)
    if until is not None:
        stmt = stmt.where(CardOrder.paid_at < until)
    return stmt


def cards(db: DB, since=None, until=None):
    """Paid card orders in a period: {'orders', 'total'} (US cents, net of refunds)."""
    r = db.execute(_cards_paid(select(func.count(), func.coalesce(func.sum(_card_net()), 0)), since, until)).one()
    return {'orders': r[0], 'total': int(r[1])}


def cards_by(db: DB, unit, since):
    """Card sales per Beijing-time day or month since a moment: {date: (cents, orders)}."""
    bucket = func.date_trunc(unit, func.timezone('Asia/Shanghai', CardOrder.paid_at))
    rows = db.execute(_cards_paid(select(bucket, func.coalesce(func.sum(_card_net()), 0), func.count()), since).group_by(bucket)).all()
    return {r[0].date(): (int(r[1]), r[2]) for r in rows}


def month_start(d=None, back=0):
    """Start of the Beijing-time month `back` months before the one containing d (default now)."""
    d = (d or datetime.now(CST)).astimezone(CST)
    y, m = d.year, d.month - back
    while m < 1:
        y, m = y - 1, m + 12
    return datetime(y, m, 1, tzinfo=CST)


def per_machine(db: DB, since=None, until=None):
    """{machine_id: {'orders', 'total', 'rent'}}; machine_id None collects pre-orders not delivered yet."""
    rows = db.execute(_paid(select(_machine(), func.count(), func.coalesce(func.sum(_net()), 0),
                                   func.coalesce(func.sum(_rent_share()), 0)), since, until).group_by(_machine())).all()
    return {r[0]: {'orders': r[1], 'total': int(r[2]), 'rent': int(r[3])} for r in rows}


def totals(db: DB):
    def one(since=None, until=None):
        r = db.execute(_paid(select(func.count(), func.coalesce(func.sum(_net()), 0), func.coalesce(func.sum(_rent_share()), 0)),
                             since, until)).one()
        c = cards(db, since, until)
        return {'orders': r[0] + c['orders'], 'total': int(r[1]) + c['total'], 'rent': int(r[2]), 'ai': int(r[1]) - int(r[2]),
                'cards': c['total'], 'card_orders': c['orders']}
    day0 = datetime.now(CST).replace(hour=0, minute=0, second=0, microsecond=0)
    return {'all': one(), 'month': one(month_start()), 'last_month': one(month_start(back=1), month_start()), 'today': one(day0),
            'year': one(datetime(day0.year, 1, 1, tzinfo=CST))}


def monthly(db: DB, n=12):
    """The last n months, oldest first: [{'label', 'start', 'total', 'rent', 'ai', 'cards', 'orders'}]."""
    start = month_start(back=n - 1)
    sold = cards_by(db, 'month', start)
    bucket = func.date_trunc('month', func.timezone('Asia/Shanghai', Order.paid_at))
    rows = db.execute(_paid(select(bucket, func.count(), func.coalesce(func.sum(_net()), 0),
                                   func.coalesce(func.sum(_rent_share()), 0)), start).group_by(bucket)).all()
    got = {(r[0].year, r[0].month): r for r in rows}
    out = []
    for i in range(n - 1, -1, -1):
        s = month_start(back=i)
        r = got.get((s.year, s.month))
        total, rent = (int(r[2]), int(r[3])) if r else (0, 0)
        card, card_n = sold.get(s.date(), (0, 0))
        out.append({'label': '%d月' % s.month, 'year': s.year, 'month': s.month, 'start': s, 'total': total + card, 'rent': rent,
                    'ai': total - rent, 'cards': card, 'orders': (r[1] if r else 0) + card_n})
    return out


def by_spec(db: DB):
    """Revenue grouped by model and chip: {(model, chip): {'orders', 'total', 'rent'}}."""
    rows = db.execute(_paid(select(Order.model, Order.chip, func.count(), func.coalesce(func.sum(_net()), 0),
                                   func.coalesce(func.sum(_rent_share()), 0))).group_by(Order.model, Order.chip)).all()
    return {(r[0], r[1]): {'orders': r[2], 'total': int(r[3]), 'rent': int(r[4])} for r in rows}


def mrr(db: DB):
    """Monthly recurring revenue: for every active rental, its latest payment spread over the months it bought.
    Returns {'total', 'rent', 'devices'} in US cents per month, and {device_id: fen per month}."""
    ids = [d for (d,) in db.execute(select(Device.id).where(Device.status == 'active'))]
    per_device = {}
    total = rent = 0
    if ids:
        rows = db.execute(select(Order).where(Order.device_id.in_(ids), Order.status == 'delivered')
                          .order_by(Order.device_id, Order.paid_at.desc())).scalars().all()
        for o in rows:
            if o.device_id in per_device or not o.months:
                continue
            net = o.total - (o.refund_amount or 0)
            month_total = net // o.months
            month_rent = (net * (o.rent - o.discount) // o.total // o.months) if o.total else 0
            per_device[o.device_id] = month_total
            total += month_total
            rent += month_rent
    return {'total': total, 'rent': rent, 'devices': len(per_device)}, per_device
