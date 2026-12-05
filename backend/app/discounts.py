"""Discount codes. They only reduce the machine rent (never AI subscriptions or ban protection)."""
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DB

from .models import DiscountCode, Order, now
from .pricing import half_up

class DiscountError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code            # translated by the frontend: discount_<code>


def normalize(code):
    return (code or '').strip().upper()[:40]


def find(db: DB, code: str, *, user_id, model, months, kind, lock=False, as_guest=False):
    """The usable discount code, or DiscountError explaining why not. as_guest: for an order placed without signing in
    (app/guest.py), whose own unpaid orders count against "per customer"; for a signed-in customer the orders someone
    placed with their address and never paid do not."""
    code = normalize(code)
    if not code:
        return None
    q = select(DiscountCode).where(DiscountCode.code == code)
    if lock:
        q = q.with_for_update()
    d = db.execute(q).scalar_one_or_none()
    if not d or not d.active:
        raise DiscountError('invalid')
    t = now()
    if d.starts_at and t < d.starts_at:
        raise DiscountError('not_started')
    if d.ends_at and t > d.ends_at:
        raise DiscountError('expired')
    if d.max_uses is not None:
        # paid uses plus orders still waiting for payment, so a burst of unpaid orders cannot exceed the limit
        pending = db.execute(select(func.count()).select_from(Order).where(Order.discount_code == d.code, Order.status == 'unpaid')).scalar_one()
        if d.used_count + pending >= d.max_uses:
            raise DiscountError('used_up')
    if d.model and d.model != model:
        raise DiscountError('wrong_model')
    if months < (d.min_months or 1):
        raise DiscountError('min_months')
    if d.new_orders_only and kind != 'new':
        raise DiscountError('new_only')
    if d.per_user is not None and user_id:
        visible = Order.guest.is_(True) if as_guest else or_(Order.guest.is_(False), Order.paid_at.is_not(None))
        used = db.execute(select(func.count()).select_from(Order).where(
            Order.user_id == user_id, Order.discount_code == d.code, visible,
            or_(Order.paid_at.is_not(None), Order.status == 'unpaid'))).scalar_one()
        if used >= d.per_user:
            raise DiscountError('already_used')
    return d


def amount(d: DiscountCode):
    """A function rent -> cents off, for pricing.quote."""
    if d is None:
        return None
    if d.kind == 'percent':
        pct = max(0, min(100, d.value))
        return lambda rent: half_up(Decimal(rent) * pct / 100)
    return lambda rent: min(rent, max(0, d.value))


def describe(d: DiscountCode):
    if d.kind == 'percent':
        return '%d%%' % d.value
    return '$%d.%02d' % divmod(d.value, 100)
