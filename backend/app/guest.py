"""Buying without an account: a Mac or cards bought with only an email address.

The order belongs to the account of that address. When the address has no account yet, a guest account is made for it:
no password, it cannot sign in. Signing up with the address (the e-mailed code proves the mailbox) turns the guest
account into a normal one, so everything bought under the address is already there: Macs under My Devices, cards on
their order pages. An address that already has an account gets the order straight into it.

Anybody can type any address, so nothing here may depend on, or reveal, whether the address has an account:
  · a guest order that was never paid is not shown in any account and no email goes out about it, so nobody can fill a
    stranger's account or mailbox with orders. Once paid it shows like any other order.
  · the limits a guest order meets count only guest orders of that address (never the account's own orders), the
    customer's own discount is never applied, and the card shop treats every guest as a new customer.
  · guest card orders hold no stock while unpaid (they take free cards when the payment arrives, else wait as a
    pre-order), so a script cannot lock up the shelf with orders it never pays.
The buyer's browser gets a token for the order (an HMAC of its number) to follow it before signing up."""
import hashlib
import hmac
import re

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DB

from .config import settings
from .models import AuditLog, CardOrder, Invoice, Order, User, now

MAX_UNPAID = 3          # unpaid guest orders per address (Mac and cards counted separately)
PAID = ('preorder', 'delivered')


class GuestError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


def token(no):
    """The order's follow-up token, given to the browser that placed it."""
    return hmac.new(settings.secret_key.encode(), b'guest-order:' + no.encode(), hashlib.sha256).hexdigest()[:32]


def token_ok(no, t):
    return bool(t) and bool(re.fullmatch(r'[0-9a-f]{32}', t)) and hmac.compare_digest(token(no), t)


def shown(cls):
    """Orders a customer sees in their account: not the ones someone placed without signing in and never paid."""
    return or_(cls.guest.is_(False), cls.paid_at.is_not(None))


def owner(db: DB, email, lang):
    """The account a purchase with this address goes to: its account, else a guest account made for it now.
    Refused for back-office and disabled accounts, which must not receive goods they cannot open."""
    owner_query = select(User).where(User.email == email).with_for_update().execution_options(populate_existing=True)
    u = db.execute(owner_query).scalar_one_or_none()
    if u is None:
        sp = db.begin_nested()
        try:
            u = User(email=email, password_hash='', status='guest', role='user', lang=lang)
            db.add(u)
            db.flush()
            sp.commit()
        except IntegrityError:                          # the same address at the same moment
            sp.rollback()
            u = db.execute(owner_query).scalar_one()
    if u.role == 'admin' or u.status == 'disabled':
        raise GuestError('email_unavailable')
    return u


def unpaid(db: DB, cls, user_id):
    return db.execute(select(func.count()).select_from(cls).where(cls.user_id == user_id, cls.guest.is_(True),
                                                                  cls.status == 'unpaid')).scalar_one()


def holdings(db: DB, user_id):
    """Paid Mac orders and card orders of an account: what a sign-up found waiting."""
    macs = db.execute(select(func.count()).select_from(Order).where(Order.user_id == user_id, Order.status.in_(PAID))).scalar_one()
    cards = db.execute(select(func.count()).select_from(CardOrder).where(CardOrder.user_id == user_id, CardOrder.status.in_(PAID))).scalar_one()
    return {'orders': macs, 'cards': cards}


def claim(db: DB, u: User):
    """A guest account was signed up for: it becomes a normal account. Returns what was waiting in it."""
    u.status = 'active'
    u.claimed_at = now()
    got = holdings(db, u.id)
    db.add(AuditLog(actor_id=u.id, action='guest_claimed', target=u.email,
                    detail='%d 个 Mac 订单，%d 个点卡订单' % (got['orders'], got['cards'])))
    return got


def mask(email):
    """j***@example.com"""
    name, _, domain = email.partition('@')
    return (name[:1] + '***' if len(name) > 1 else name + '***') + '@' + domain


def find(db: DB, no, lock=False):
    """A Mac order (MB…) or card order (CD…) placed without signing in, by number."""
    no = (no or '')[:32]
    cls = CardOrder if no.startswith('CD') else Order
    q = select(cls).where(cls.no == no, cls.guest.is_(True))
    if lock:
        q = q.with_for_update()
    return db.execute(q).scalar_one_or_none()


def move(db: DB, o, email):
    """Back office: give an order to another address (the buyer mistyped theirs). Only while the address it went to was
    never signed up for, and not after a refund. Returns the new owner; the caller logs it."""
    old = o.user
    if old.status != 'guest':
        raise GuestError('claimed')
    if o.status == 'refunded' or o.refund_amount:
        raise GuestError('refunded')
    new = owner(db, email, old.lang)
    if new.id == old.id:
        raise GuestError('same')
    o.user_id = new.id
    o.user = new
    if isinstance(o, Order):
        if o.device is not None:
            o.device.user_id = new.id
            o.device.user = new
    # The receipt follows the order, and names the address that now owns it (not the mistyped one).
    for inv in db.execute(select(Invoice).where((Invoice.order_id if isinstance(o, Order) else Invoice.card_order_id) == o.id)).scalars():
        inv.user_id = new.id
        inv.billing = dict(inv.billing or {}, email=new.email)
    if o.contact and new.status == 'guest' and not new.contact:
        new.contact = o.contact
    db.flush()
    return new


MOVE_ERRORS = {'claimed': '这个邮箱已经注册了，订单已经在客户的账户里，不能再改', 'refunded': '退过款的订单不能改提货邮箱',
               'same': '新邮箱和原来的一样', 'email_unavailable': '这个邮箱属于后台账号或已停用的账户，不能接收订单'}


def notice_moved(o):
    """After a move: the new address gets the payment email again (nothing for an unpaid order)."""
    from . import mailer
    if isinstance(o, CardOrder):
        if o.status == 'delivered':
            mailer.send_card_delivered(o)
        elif o.status == 'preorder':
            mailer.send_card_preorder(o)
    elif o.status == 'delivered':
        mailer.send_delivered(o)
    elif o.status == 'preorder':
        mailer.send_preorder(o)
