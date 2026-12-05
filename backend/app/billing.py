"""Account balance, credit line and top-ups.

The balance is in US cents, like every price. It may go below zero, down to -credit_limit: an admin can grant a
trusted customer a credit line so machines start at once and are paid for afterwards. When the balance goes below
zero the debt has to be repaid within credit_grace_days (a back-office setting). Past that date the account is
overdue: it cannot start new machines or renew existing ones until the balance is back at zero or above. Machines
that are running keep running.

Every change of the balance goes through post(), which writes one ledger line (BalanceTxn). Callers lock the user
row first (lock()) so two requests cannot spend the same money."""
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from . import fulfill, mailer, notify, store
from .models import AuditLog, BalanceTxn, Order, TopUp, User, now

TOPUP_MIN = 1000            # $10
TOPUP_MAX = 1000000         # $10,000 per top-up
CREDIT_MAX = 10000000       # $100,000, a sanity limit for the credit-line field


class BillingError(Exception):
    def __init__(self, code, status=402):
        super().__init__(code)
        self.code = code
        self.status = status


def grace_days(db: DB):
    try:
        return max(0, min(365, int(store.get(db, 'credit_grace_days'))))
    except ValueError:
        return 7


def lock(db: DB, user_id) -> User:
    """The user row, locked until the transaction ends, with fresh balance figures."""
    return db.execute(select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)).scalar_one()


def due_at(db: DB, u: User):
    return u.debt_since + timedelta(days=grace_days(db)) if u.balance < 0 and u.debt_since else None


def overdue(db: DB, u: User):
    d = due_at(db, u)
    return bool(d and now() > d)


def state(db: DB, u: User):
    d = due_at(db, u)
    return {'balance': u.balance, 'credit_limit': u.credit_limit, 'available': u.balance + u.credit_limit,
            'debt': max(0, -u.balance), 'debt_since': u.debt_since, 'due_at': d, 'overdue': bool(d and now() > d),
            'grace_days': grace_days(db)}


def post(db: DB, u: User, kind, amount, order=None, topup=None, actor=None, note=None, card_order=None):
    """Change the balance by amount (signed cents) and write the ledger line. u must be locked."""
    u.balance = int(u.balance) + int(amount)
    if u.balance < 0:
        if u.debt_since is None:
            u.debt_since = now()
    else:
        u.debt_since = None
        u.overdue_notified = False
    t = BalanceTxn(user_id=u.id, kind=kind, amount=int(amount), balance_after=u.balance, order_id=order.id if order else None,
                   topup_id=topup.id if topup else None, card_order_id=card_order.id if card_order else None, actor_id=actor.id if actor else None, note=(note or '').strip()[:500] or None)
    db.add(t)
    db.flush()
    return t


def check_can_buy(db: DB, u: User):
    """New machines and renewals stop while the account is overdue, whatever the payment method."""
    if overdue(db, u):
        raise BillingError('account_overdue')


def pay_with_balance(db: DB, u: User, order: Order):
    """Pay an unpaid order from the balance and credit line, then deliver it like any paid order. u must be locked."""
    check_can_buy(db, u)
    if order.status != 'unpaid':
        raise BillingError('not_unpaid', 409)
    if u.balance + u.credit_limit < order.total:
        raise BillingError('insufficient_funds')
    t = post(db, u, 'charge', -order.total, order=order)
    order.total_cny = 0                     # nothing goes through the payment gateway
    fulfill.on_paid(db, order, 'BAL-%d' % t.id, {'balance_txn': t.id, 'balance_after': t.balance_after})
    return t


def refundable(order: Order):
    """US cents of this order that have not been refunded yet."""
    return max(0, order.total - (order.refund_amount or 0)) if order.paid_at else 0


def refund_order(db: DB, order: Order, actor=None, note=None, amount=None):
    """Put (part of) a paid order's money back on the customer's balance: always for orders paid from the balance, and
    for Alipay or USDT orders when the admin chooses the balance instead of paying it back through the gateway.
    Returns the ledger line, or None when there is nothing left to refund."""
    amount = refundable(order) if amount is None else min(amount, refundable(order))
    if amount <= 0:
        return None
    u = lock(db, order.user_id)
    return post(db, u, 'refund', amount, order=order, actor=actor, note=note)


def new_topup_no(db: DB):
    import secrets
    for _ in range(20):
        no = 'TU%s%06d' % (now().strftime('%Y%m%d'), secrets.randbelow(1000000))
        if not db.execute(select(TopUp.id).where(TopUp.no == no)).first():
            return no
    raise BillingError('try_again', 500)


def credit_topup(db: DB, topup: TopUp, trade_no, raw):
    """The gateway confirmed a top-up. Idempotent: the caller holds a row lock on the top-up."""
    if topup.status == 'paid':
        return False
    if topup.status == 'cancelled':
        db.add(AuditLog(action='late_payment', target=topup.no))
    topup.status = 'paid'
    topup.paid_at = now()
    topup.trade_no = trade_no
    topup.pay_raw = raw
    u = lock(db, topup.user_id)
    post(db, u, 'topup', topup.amount, topup=topup)
    from . import receipts
    receipts.issue_topup(db, topup, u)
    db.add(AuditLog(action='topup_paid', target=topup.no, detail='%s +%d cents' % (u.email, topup.amount)))
    mailer.notify_admin_topup(topup, u)
    mailer.send_topup_paid(db, topup, u)
    notify.topup_paid(topup, u)
    return True


def cancel_stale_topups(db: DB, minutes):
    cutoff = now() - timedelta(minutes=minutes)
    rows = db.execute(select(TopUp).where(TopUp.status == 'unpaid', TopUp.created_at < cutoff)).scalars().all()
    for t in rows:
        t.status = 'cancelled'
    return len(rows)


def warn_overdue(db: DB):
    """Tell each customer once when the debt passes its due date (the flag resets when the debt is repaid)."""
    cutoff = now() - timedelta(days=grace_days(db))
    rows = db.execute(select(User).where(User.balance < 0, User.debt_since < cutoff, User.overdue_notified.is_(False))).scalars().all()
    for u in rows:
        u.overdue_notified = True
        mailer.send_overdue(db, u, due_at(db, u))
        notify.alert(db, '<b>客户欠费逾期</b>\n%s 欠费 $%d.%02d，补款期限已过，系统已暂停他的新开通和续费。' % (
            notify.e(u.email), *divmod(-u.balance, 100)))
        db.add(AuditLog(action='overdue', target=u.email, detail='debt %d cents' % -u.balance))
    db.flush()
    return len(rows)
