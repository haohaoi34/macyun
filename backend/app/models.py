"""Database tables. Money is stored in integer US cents; the CNY amount actually charged is stored in fen."""
from datetime import datetime, timezone

from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, case, func, text
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now():
    return datetime.now(timezone.utc)


TS = DateTime(timezone=True)


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default='user')          # user | admin
    admin_role: Mapped[str | None] = mapped_column(String(16))             # admins: owner (default) | finance | ops | support
    terms_version: Mapped[str | None] = mapped_column(String(32))
    terms_accepted_at: Mapped[datetime | None] = mapped_column(TS)
    # guest: made by a purchase without an account (only an email given). It has no password and cannot sign in; the
    # first sign-up with this address (the e-mailed code proves the mailbox) turns it into a normal account with the
    # orders, devices and cards already in it.
    status: Mapped[str] = mapped_column(String(16), default='active')      # active | disabled | guest
    claimed_at: Mapped[datetime | None] = mapped_column(TS)                 # a guest account was signed up for
    lang: Mapped[str] = mapped_column(String(8), default='en')
    contact: Mapped[str | None] = mapped_column(String(120))               # WeChat ID or Telegram, from the last order
    note: Mapped[str | None] = mapped_column(Text)                          # internal note, admins only
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    last_login_at: Mapped[datetime | None] = mapped_column(TS)
    totp_secret: Mapped[str | None] = mapped_column(Text)                   # two-step sign-in for admins, encrypted
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    totp_last: Mapped[int | None] = mapped_column(BigInteger)               # last time step used, blocks replays
    # Wallet, in US cents. The balance can go below zero down to -credit_limit (a credit line an admin grants), so a
    # trusted customer can start machines first and pay afterwards. debt_since: when the balance last went below zero.
    balance: Mapped[int] = mapped_column(BigInteger, default=0, server_default='0')
    credit_limit: Mapped[int] = mapped_column(BigInteger, default=0, server_default='0')
    debt_since: Mapped[datetime | None] = mapped_column(TS)
    overdue_notified: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    api_access: Mapped[str] = mapped_column(String(16), default='none', server_default='none')  # none | pending | approved | rejected | suspended
    # A discount just for this customer, set in the back office: percent off the machine rent and percent off AI
    # subscriptions, on new orders and renewals (website and API) until discount_until (no date = no end). A discount
    # code is not added on top: the customer gets whichever takes more off the rent.
    rent_discount_pct: Mapped[int | None] = mapped_column(Integer)
    ai_discount_pct: Mapped[int | None] = mapped_column(Integer)
    discount_until: Mapped[datetime | None] = mapped_column(TS)
    discount_note: Mapped[str | None] = mapped_column(String(200))
    # Billing details printed on receipts (the customer fills them in under Account -> Settings).
    bill_name: Mapped[str | None] = mapped_column(String(120))
    bill_company: Mapped[str | None] = mapped_column(String(160))
    bill_tax_id: Mapped[str | None] = mapped_column(String(64))
    bill_address: Mapped[str | None] = mapped_column(Text)
    admin_ips: Mapped[str | None] = mapped_column(Text)               # screen accounts: the addresses the wall screen may sign in from
    recovery_codes: Mapped[str | None] = mapped_column(Text)          # customers with two-step sign-in: JSON list of sha256 of unused codes
    notify: Mapped[dict | None] = mapped_column(JSON)                 # customers: which optional e-mails they want (see mailer.wants)

    orders: Mapped[list['Order']] = relationship(back_populates='user', order_by='Order.id.desc()')
    devices: Mapped[list['Device']] = relationship(back_populates='user', order_by='Device.id.desc()')


class Session(Base):
    __tablename__ = 'sessions'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)           # sha256 of the cookie token
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    expires_at: Mapped[datetime] = mapped_column(TS)
    ip: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str | None] = mapped_column(String(255))
    # The website and the back office never share a sign-in: 'user' sessions come from the customer sign-in and only
    # work on the website, 'admin' sessions come from /admin/login and only work in the back office.
    kind: Mapped[str] = mapped_column(String(8), default='user', server_default='user')     # user | admin
    mfa: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')        # admin: authenticator code checked
    last_seen_at: Mapped[datetime | None] = mapped_column(TS)                                # admin: signed out after 30 idle minutes
    verified_until: Mapped[datetime | None] = mapped_column(TS)                              # admin: a code for a money action covers 5 minutes
    user: Mapped[User] = relationship()


class EmailCode(Base):
    __tablename__ = 'email_codes'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), index=True)
    purpose: Mapped[str] = mapped_column(String(16))                        # register | reset
    code_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    expires_at: Mapped[datetime] = mapped_column(TS)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    ip: Mapped[str | None] = mapped_column(String(64))


class Setting(Base):
    __tablename__ = 'settings'
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class Machine(Base):
    """A physical Mac in the data center. Secret fields are encrypted (see security.seal)."""
    __tablename__ = 'machines'
    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(80))                          # internal name or serial number
    model: Mapped[str] = mapped_column(String(32))
    chip: Mapped[str] = mapped_column(String(32))
    cpu: Mapped[int] = mapped_column(Integer)
    gpu: Mapped[int] = mapped_column(Integer)
    memory_gb: Mapped[int] = mapped_column(Integer)
    storage_gb: Mapped[int] = mapped_column(Integer)
    ip: Mapped[str | None] = mapped_column(String(64))                      # the address customers connect to
    # True while `ip` is the public address the agent reports from (filled in and kept up to date by itself); an address
    # typed in the back office switches this off and is never overwritten.
    ip_auto: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    ssh_user: Mapped[str | None] = mapped_column(String(64))
    ssh_password: Mapped[str | None] = mapped_column(Text)
    uu_code: Mapped[str | None] = mapped_column(String(64))                 # UU 远程 device code
    uu_password: Mapped[str | None] = mapped_column(Text)
    sunlogin_id: Mapped[str | None] = mapped_column(String(64))             # 向日葵 识别码
    sunlogin_code: Mapped[str | None] = mapped_column(Text)                 # 向日葵 验证码 / 访问密码
    status: Mapped[str] = mapped_column(String(16), default='available')    # available | rented | maintenance | recycle
    # True once a customer has had this machine: before it is rented again it must be wiped and get new passwords
    dirty: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    updated_at: Mapped[datetime] = mapped_column(TS, default=now, onupdate=now)

    # Fleet agent (the macyun program installed on the Mac, see app/agent/). Empty for machines managed by hand.
    serial: Mapped[str | None] = mapped_column(String(32), unique=True)    # Apple serial number, matches a re-installed Mac
    agent_token: Mapped[str | None] = mapped_column(String(64), unique=True)  # sha256 of the agent's secret
    agent_version: Mapped[str | None] = mapped_column(String(32))
    agent_seen_at: Mapped[datetime | None] = mapped_column(TS)              # last heartbeat
    agent_ip: Mapped[str | None] = mapped_column(String(64))                # address the heartbeat came from
    lan_ip: Mapped[str | None] = mapped_column(String(64))
    hostname: Mapped[str | None] = mapped_column(String(80))
    hw_model: Mapped[str | None] = mapped_column(String(32))                # e.g. Mac16,10
    os_version: Mapped[str | None] = mapped_column(String(40))
    console_user: Mapped[str | None] = mapped_column(String(64))            # who is logged in at the screen
    access: Mapped[str | None] = mapped_column(String(16))                  # open | locked (remote access for the customer)
    activation_lock: Mapped[bool | None] = mapped_column(Boolean)
    metrics: Mapped[dict | None] = mapped_column(JSON)                      # latest snapshot, see fleet.heartbeat
    tools: Mapped[dict | None] = mapped_column(JSON)                        # remote tools: installed / running
    alerts: Mapped[dict | None] = mapped_column(JSON)                       # open alerts, so each is mailed once
    provisioned_at: Mapped[datetime | None] = mapped_column(TS)             # last finished set-up
    cost_cny: Mapped[int | None] = mapped_column(BigInteger)                # purchase cost in fen, for payback
    purchased_at: Mapped[datetime | None] = mapped_column(TS)
    released_at: Mapped[datetime | None] = mapped_column(TS)                # a customer's rental on it last ended
    setup_done_at: Mapped[datetime | None] = mapped_column(TS)              # agent: when macOS was last set up (erased)
    # A spare: kept back for replacing a customer's broken Mac, never sold to new orders (see fleet.deliverable).
    spare: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')

    __table_args__ = (Index('ix_machines_spec', 'model', 'chip', 'cpu', 'gpu', 'memory_gb', 'storage_gb', 'status'),
                      Index('uq_machines_label', 'label', unique=True))

    @property
    def spec_key(self):
        return spec_key(self.model, self.chip, self.cpu, self.gpu, self.memory_gb, self.storage_gb)


def spec_key(model, chip, cpu, gpu, memory_gb, storage_gb):
    return '%s|%s|%d|%d|%d|%d' % (model, chip, cpu, gpu, memory_gb, storage_gb)


class AgentPairing(Base):
    """A Mac installer awaiting owner approval or collecting its short-lived enrolment response."""
    __tablename__ = 'agent_pairings'
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    code: Mapped[str] = mapped_column(String(8))
    serial: Mapped[str] = mapped_column(String(32))
    hostname: Mapped[str] = mapped_column(String(80))
    ip: Mapped[str] = mapped_column(String(64))
    metadata_fields: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(16), default='pending')
    machine_id: Mapped[int | None] = mapped_column(ForeignKey('machines.id', ondelete='SET NULL'), index=True)
    sealed_token: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now, index=True)
    expires_at: Mapped[datetime] = mapped_column(TS, index=True)


class DiscountCode(Base):
    __tablename__ = 'discount_codes'
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)  # stored upper-case
    kind: Mapped[str] = mapped_column(String(8))                            # percent | fixed
    value: Mapped[int] = mapped_column(Integer)                             # percent (1-100) or US cents
    model: Mapped[str | None] = mapped_column(String(32))                   # only for this model; None = all
    min_months: Mapped[int] = mapped_column(Integer, default=1)
    new_orders_only: Mapped[bool] = mapped_column(Boolean, default=False)   # not valid for renewals
    starts_at: Mapped[datetime | None] = mapped_column(TS)
    ends_at: Mapped[datetime | None] = mapped_column(TS)
    max_uses: Mapped[int | None] = mapped_column(Integer)                   # None = unlimited
    per_user: Mapped[int | None] = mapped_column(Integer, default=1)        # None = unlimited
    used_count: Mapped[int] = mapped_column(Integer, default=0)             # paid orders only
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class Order(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    kind: Mapped[str] = mapped_column(String(8), default='new')             # new | renew
    device_id: Mapped[int | None] = mapped_column(ForeignKey('devices.id'))  # renewals, and new orders once paid
    lang: Mapped[str] = mapped_column(String(8), default='en')
    model: Mapped[str] = mapped_column(String(32))
    chip: Mapped[str] = mapped_column(String(32))
    cpu: Mapped[int] = mapped_column(Integer)
    gpu: Mapped[int] = mapped_column(Integer)
    memory_gb: Mapped[int] = mapped_column(Integer)
    storage_gb: Mapped[int] = mapped_column(Integer)
    months: Mapped[int] = mapped_column(Integer)
    ai: Mapped[list] = mapped_column(JSON, default=list)                    # [{provider, brand, name, official, price, guard, guard_price}]
    machine_monthly: Mapped[int] = mapped_column(Integer)                   # cents per month, before the term discount
    ai_monthly: Mapped[int] = mapped_column(Integer, default=0)
    rent: Mapped[int] = mapped_column(Integer)                              # machine rent for the term, after the term discount
    discount_code: Mapped[str | None] = mapped_column(String(40))
    discount: Mapped[int] = mapped_column(Integer, default=0)               # taken off the machine rent (code or customer discount)
    discount_source: Mapped[str | None] = mapped_column(String(8))          # code | user: which discount `discount` is
    ai_discount: Mapped[int] = mapped_column(Integer, default=0, server_default='0')  # taken off the AI subscriptions (customer discount)
    total: Mapped[int] = mapped_column(Integer)                             # US cents due
    rate: Mapped[str] = mapped_column(String(16))                           # CNY per USD used for this order
    total_cny: Mapped[int] = mapped_column(BigInteger)                      # fen actually charged
    pay_method: Mapped[str] = mapped_column(String(16), default='alipay')   # alipay | usdt | balance (wxpay: old orders only)
    pay_ref: Mapped[str | None] = mapped_column(String(64))                 # the gateway's id for the open payment (epusdt trade_id)
    pay_url: Mapped[str | None] = mapped_column(Text)                       # its checkout page, reused until it expires
    pay_expires: Mapped[datetime | None] = mapped_column(TS)
    pay_attempt: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    pay_refs: Mapped[str | None] = mapped_column(Text)                      # every gateway trade id issued for this order, comma separated
    api_key_id: Mapped[int | None] = mapped_column(ForeignKey('api_keys.id'))   # placed through the API with this key
    idempotency_key: Mapped[str | None] = mapped_column(String(64))         # API clients: retrying the same request never orders twice
    idempotency_hash: Mapped[str | None] = mapped_column(String(64))        # sha256 of that request, so a different request with the key is refused
    reference: Mapped[str | None] = mapped_column(String(64))               # API clients: their own id for the order (their customer, their job)
    refund_amount: Mapped[int | None] = mapped_column(BigInteger)           # US cents refunded
    renewal_reversed: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    refund_ref: Mapped[str | None] = mapped_column(String(120))             # the refund's transaction number or note
    contact: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)
    # Placed without signing in, with only an email (see app/guest.py). Until it is paid nobody sees it in an account
    # and no email goes out about it.
    guest: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    status: Mapped[str] = mapped_column(String(16), default='unpaid', index=True)  # unpaid | cancelled | preorder | delivered | refunded
    trade_no: Mapped[str | None] = mapped_column(String(64))
    pay_raw: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    paid_at: Mapped[datetime | None] = mapped_column(TS, index=True)
    delivered_at: Mapped[datetime | None] = mapped_column(TS)
    deadline_at: Mapped[datetime | None] = mapped_column(TS)                # pre-orders: activation promised by
    alerted: Mapped[bool] = mapped_column(Boolean, default=False)           # admin already warned about the deadline
    late_notified: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')  # customer told the deadline passed
    pay_reminded: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')   # customer reminded to pay
    machine_id: Mapped[int | None] = mapped_column(ForeignKey('machines.id'), index=True)  # the Mac this payment was for (revenue)

    user: Mapped[User] = relationship(back_populates='orders')
    device: Mapped['Device | None'] = relationship(foreign_keys=[device_id], post_update=True)

    __table_args__ = (UniqueConstraint('user_id', 'idempotency_key', name='uq_orders_user_idempotency'),
                      Index('ix_orders_user_reference', 'user_id', 'reference'))

    @property
    def spec_key(self):
        return spec_key(self.model, self.chip, self.cpu, self.gpu, self.memory_gb, self.storage_gb)


class Device(Base):
    """What a customer rents: one machine, from delivery until expiry. Pending while the order is a pre-order."""
    __tablename__ = 'devices'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey('orders.id', use_alter=True, name='fk_devices_order'))
    machine_id: Mapped[int | None] = mapped_column(ForeignKey('machines.id'), index=True)
    model: Mapped[str] = mapped_column(String(32))
    chip: Mapped[str] = mapped_column(String(32))
    cpu: Mapped[int] = mapped_column(Integer)
    gpu: Mapped[int] = mapped_column(Integer)
    memory_gb: Mapped[int] = mapped_column(Integer)
    storage_gb: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), default='pending', index=True)  # pending | active | expired | released
    ai: Mapped[list] = mapped_column(JSON, default=list)                    # [{provider, brand, name, guard, status: pending|active}]
    starts_at: Mapped[datetime | None] = mapped_column(TS)
    ends_at: Mapped[datetime | None] = mapped_column(TS)
    reminded_days: Mapped[int | None] = mapped_column(Integer)              # the last expiry reminder sent (7, 3, 1, 0 days before)
    wipe_warned: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')  # last reminder before erasing went out
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')  # renew from the balance before it ends
    auto_renew_tried: Mapped[datetime | None] = mapped_column(TS)           # last automatic renewal attempt
    name: Mapped[str | None] = mapped_column(String(40))                   # the customer's own name for it ("构建机")
    created_at: Mapped[datetime] = mapped_column(TS, default=now)

    user: Mapped[User] = relationship(back_populates='devices')
    machine: Mapped[Machine | None] = relationship()
    order: Mapped[Order] = relationship(foreign_keys=[order_id])

    __table_args__ = (Index('uq_devices_current_machine', 'machine_id', unique=True,
                            postgresql_where=text("status IN ('active', 'expired')"),
                            sqlite_where=text("status IN ('active', 'expired')")),)

    @hybrid_property
    def effective_status(self):
        """Customer access expires at the lease deadline even while the maintenance worker is catching up."""
        if self.status == 'active' and self.ends_at is not None and self.ends_at <= now():
            return 'expired'
        return self.status

    @effective_status.expression
    def effective_status(cls):
        return case(((cls.status == 'active') & (cls.ends_at <= func.now()), 'expired'), else_=cls.status)


class HostingRequest(Base):
    __tablename__ = 'hosting_requests'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    device_type: Mapped[str] = mapped_column(String(32))
    spec: Mapped[str | None] = mapped_column(Text)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    email: Mapped[str] = mapped_column(String(254))
    contact: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)
    lang: Mapped[str] = mapped_column(String(8), default='en')
    status: Mapped[str] = mapped_column(String(16), default='new')          # new | quoted | done | closed
    admin_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class Ticket(Base):
    """A support request from a customer, usually about one rented device. Staff answer it in the back office.
    open: waiting for staff · answered: staff replied, waiting for the customer · closed."""
    __tablename__ = 'tickets'
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[str] = mapped_column(String(20), unique=True)                # T20261203123456
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    device_id: Mapped[int | None] = mapped_column(ForeignKey('devices.id'))
    category: Mapped[str] = mapped_column(String(16))                       # connect | network | hardware | ai | billing | other
    status: Mapped[str] = mapped_column(String(16), default='open', index=True)
    lang: Mapped[str] = mapped_column(String(8), default='en')
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    updated_at: Mapped[datetime] = mapped_column(TS, default=now, index=True)
    user_seen_at: Mapped[datetime | None] = mapped_column(TS)               # the customer last opened it: newer staff replies are unread

    user: Mapped[User] = relationship()
    device: Mapped[Device | None] = relationship()
    messages: Mapped[list['TicketMessage']] = relationship(back_populates='ticket', order_by='TicketMessage.id')


class TicketMessage(Base):
    __tablename__ = 'ticket_messages'
    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey('tickets.id', ondelete='CASCADE'), index=True)
    staff: Mapped[bool] = mapped_column(Boolean, default=False)
    author_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)

    ticket: Mapped[Ticket] = relationship(back_populates='messages')


class TopUp(Base):
    """Money a customer adds to the account balance, paid through the same payment gateway as orders."""
    __tablename__ = 'topups'
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[str] = mapped_column(String(32), unique=True, index=True)    # TU20261203123456
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    amount: Mapped[int] = mapped_column(Integer)                            # US cents credited
    rate: Mapped[str] = mapped_column(String(16))
    amount_cny: Mapped[int] = mapped_column(BigInteger)                     # fen charged
    pay_method: Mapped[str] = mapped_column(String(16))                     # alipay | usdt
    pay_ref: Mapped[str | None] = mapped_column(String(64))
    pay_url: Mapped[str | None] = mapped_column(Text)
    pay_expires: Mapped[datetime | None] = mapped_column(TS)
    pay_attempt: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    pay_refs: Mapped[str | None] = mapped_column(Text)
    lang: Mapped[str] = mapped_column(String(8), default='en')
    status: Mapped[str] = mapped_column(String(16), default='unpaid', index=True)  # unpaid | paid | cancelled
    trade_no: Mapped[str | None] = mapped_column(String(64))
    pay_raw: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    paid_at: Mapped[datetime | None] = mapped_column(TS)

    user: Mapped[User] = relationship()


class BrowserCheckout(Base):
    __tablename__ = 'browser_checkouts'
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), primary_key=True)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    local_no: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class PaymentAttempt(Base):
    __tablename__ = 'payment_attempts'
    id: Mapped[int] = mapped_column(primary_key=True)
    local_no: Mapped[str] = mapped_column(String(32), index=True)
    provider: Mapped[str] = mapped_column(String(16))
    merchant: Mapped[str] = mapped_column(String(100))
    merchant_order: Mapped[str] = mapped_column(String(64))
    gateway: Mapped[str] = mapped_column(Text)
    trade_no: Mapped[str | None] = mapped_column(String(128))
    currency: Mapped[str] = mapped_column(String(3))
    amount: Mapped[int] = mapped_column(BigInteger)
    token: Mapped[str | None] = mapped_column(String(32))
    network: Mapped[str | None] = mapped_column(String(32))
    address: Mapped[str | None] = mapped_column(String(200))
    token_amount: Mapped[str | None] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(16))  # opening | unknown | open
    created_at: Mapped[datetime] = mapped_column(TS, default=now)

    __table_args__ = (UniqueConstraint('provider', 'merchant', 'merchant_order', name='uq_payment_attempt_merchant_order'),
                      UniqueConstraint('provider', 'merchant', 'trade_no', name='uq_payment_attempt_trade'))


class PaymentReceipt(Base):
    __tablename__ = 'payment_receipts'
    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(16))
    merchant: Mapped[str] = mapped_column(String(100))
    trade_no: Mapped[str] = mapped_column(String(128))
    merchant_order: Mapped[str] = mapped_column(String(64))
    local_no: Mapped[str] = mapped_column(String(32), index=True)
    evidence: Mapped[dict] = mapped_column(JSON)
    state: Mapped[str] = mapped_column(String(16))  # pending | applied | review
    reason: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    reviewed_at: Mapped[datetime | None] = mapped_column(TS)
    next_at: Mapped[datetime] = mapped_column(TS, default=now)

    __table_args__ = (UniqueConstraint('provider', 'merchant', 'trade_no', name='uq_payment_receipt_trade'),
                      Index('ix_payment_receipts_due', 'state', 'next_at'))


class FinancialApproval(Base):
    __tablename__ = 'financial_approvals'

    id: Mapped[int] = mapped_column(primary_key=True)
    target: Mapped[str] = mapped_column(String(40), index=True)
    action: Mapped[str] = mapped_column(String(24))
    reference_key: Mapped[str | None] = mapped_column(String(160), unique=True)
    details: Mapped[dict] = mapped_column(JSON)
    submitted_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    approved_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    approved_at: Mapped[datetime | None] = mapped_column(TS)


class BalanceTxn(Base):
    """One line of the account ledger. Every change of User.balance writes exactly one of these."""
    __tablename__ = 'balance_txns'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    kind: Mapped[str] = mapped_column(String(16))                           # topup | charge | refund | adjust
    amount: Mapped[int] = mapped_column(BigInteger)                         # signed US cents
    balance_after: Mapped[int] = mapped_column(BigInteger)
    order_id: Mapped[int | None] = mapped_column(ForeignKey('orders.id'))
    topup_id: Mapped[int | None] = mapped_column(ForeignKey('topups.id'))
    card_order_id: Mapped[int | None] = mapped_column(ForeignKey('card_orders.id'))
    actor_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))    # the admin who made an adjustment
    note: Mapped[str | None] = mapped_column(Text)                          # shown to the customer
    created_at: Mapped[datetime] = mapped_column(TS, default=now, index=True)

    order: Mapped[Order | None] = relationship()
    topup: Mapped[TopUp | None] = relationship()
    card_order: Mapped['CardOrder | None'] = relationship()
    actor: Mapped[User | None] = relationship(foreign_keys=[actor_id])


class ApiApplication(Base):
    """A request for API access. An admin approves or rejects it; the user's api_access follows the decision."""
    __tablename__ = 'api_applications'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    company: Mapped[str | None] = mapped_column(String(160))
    website: Mapped[str | None] = mapped_column(String(255))
    use_case: Mapped[str] = mapped_column(Text)
    volume: Mapped[str | None] = mapped_column(String(32))                  # expected machines per month: 1-5 | 6-20 | 21-100 | 100+
    contact: Mapped[str | None] = mapped_column(String(120))
    lang: Mapped[str] = mapped_column(String(8), default='en')
    status: Mapped[str] = mapped_column(String(16), default='pending', index=True)  # pending | approved | rejected
    review_note: Mapped[str | None] = mapped_column(Text)                   # sent to the customer with the decision
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    reviewed_at: Mapped[datetime | None] = mapped_column(TS)

    user: Mapped[User] = relationship(foreign_keys=[user_id])
    reviewer: Mapped[User | None] = relationship(foreign_keys=[reviewer_id])


class ApiKey(Base):
    """A secret the customer's programs send as 'Authorization: Bearer <key>'. Only a SHA-256 of it is stored; the
    key itself is shown once, when it is created."""
    __tablename__ = 'api_keys'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    name: Mapped[str] = mapped_column(String(60))
    prefix: Mapped[str] = mapped_column(String(24))                         # the first characters, to tell keys apart
    last4: Mapped[str] = mapped_column(String(4))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    scope: Mapped[str] = mapped_column(String(8), default='read')           # read | trade
    allowed_ips: Mapped[str | None] = mapped_column(Text)                   # comma separated addresses or CIDR ranges; empty = any
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(TS)
    last_used_ip: Mapped[str | None] = mapped_column(String(64))
    revoked_at: Mapped[datetime | None] = mapped_column(TS)

    user: Mapped[User] = relationship()


class TgRecipient(Base):
    """A Telegram user, group or channel that receives back-office notifications through the bot."""
    __tablename__ = 'tg_recipients'
    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[str] = mapped_column(String(32))                        # 123456789 (person), -100… (group or channel)
    label: Mapped[str] = mapped_column(String(80))
    events: Mapped[list] = mapped_column(JSON, default=list)                # see notify.EVENTS
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class TgMessage(Base):
    """A queued Telegram message, written in the same transaction as the event and sent by the background worker."""
    __tablename__ = 'tg_messages'
    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[str] = mapped_column(String(32))
    label: Mapped[str | None] = mapped_column(String(80))
    event: Mapped[str] = mapped_column(String(16))
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default='queued', index=True)  # queued | sent | failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    sent_at: Mapped[datetime | None] = mapped_column(TS)


class AuditLog(Base):
    __tablename__ = 'audit_log'
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str | None] = mapped_column(String(64))
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now, index=True)
    actor: Mapped[User | None] = relationship()


class MachineJob(Base):
    """A command for the agent on one Mac. queued -> sent (handed to the agent) -> done | failed; or cancelled.
    Passwords never go in here: the agent makes new ones itself and they are stored (encrypted) on the machine."""
    __tablename__ = 'machine_jobs'
    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey('machines.id', ondelete='CASCADE'))
    kind: Mapped[str] = mapped_column(String(24))
    reason: Mapped[str | None] = mapped_column(String(32))                  # manual | batch | expired | renewed | registered ...
    args: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(12), default='queued')
    message: Mapped[str | None] = mapped_column(Text)
    result: Mapped[dict | None] = mapped_column(JSON)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    sent_at: Mapped[datetime | None] = mapped_column(TS)
    done_at: Mapped[datetime | None] = mapped_column(TS)

    machine: Mapped[Machine] = relationship()
    actor: Mapped[User | None] = relationship()

    __table_args__ = (Index('ix_machine_jobs_machine_status', 'machine_id', 'status'),)


class MachineMetric(Base):
    """One resource sample per machine per minute, kept for METRIC_DAYS."""
    __tablename__ = 'machine_metrics'
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey('machines.id', ondelete='CASCADE'))
    at: Mapped[datetime] = mapped_column(TS, default=now)
    cpu: Mapped[float | None] = mapped_column(Float)                        # percent
    mem: Mapped[float | None] = mapped_column(Float)                        # percent used
    disk: Mapped[float | None] = mapped_column(Float)                       # percent used
    gpu: Mapped[float | None] = mapped_column(Float)                        # percent
    rx: Mapped[int | None] = mapped_column(BigInteger)                      # bytes per second in
    tx: Mapped[int | None] = mapped_column(BigInteger)                      # bytes per second out

    __table_args__ = (Index('ix_machine_metrics_machine_at', 'machine_id', 'at'), Index('ix_machine_metrics_at', 'at'))


class MachineMetricHourly(Base):
    """Hourly roll-up of MachineMetric, kept for METRIC_HOURLY_DAYS, for the 30 and 90-day charts."""
    __tablename__ = 'machine_metrics_hourly'
    machine_id: Mapped[int] = mapped_column(ForeignKey('machines.id', ondelete='CASCADE'), primary_key=True)
    hour: Mapped[datetime] = mapped_column(TS, primary_key=True, index=True)
    samples: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    cpu: Mapped[float | None] = mapped_column(Float)                        # average percent
    cpu_max: Mapped[float | None] = mapped_column(Float)
    mem: Mapped[float | None] = mapped_column(Float)
    disk: Mapped[float | None] = mapped_column(Float)                       # highest percent in the hour
    gpu: Mapped[float | None] = mapped_column(Float)
    rx: Mapped[int | None] = mapped_column(BigInteger)                      # average bytes per second
    tx: Mapped[int | None] = mapped_column(BigInteger)


class OutMail(Base):
    """Outgoing email, written in the same transaction as the change it reports and sent by the background worker,
    so a rolled-back order never sends a "your Mac is ready" email."""
    __tablename__ = 'out_mail'
    id: Mapped[int] = mapped_column(primary_key=True)
    to: Mapped[str] = mapped_column(String(254))
    subject: Mapped[str] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(32))                           # code | delivered | preorder | renewed | admin
    status: Mapped[str] = mapped_column(String(16), default='queued', index=True)  # queued | sent | failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    sent_at: Mapped[datetime | None] = mapped_column(TS)
    html: Mapped[str | None] = mapped_column(Text)                          # the HTML part; body is the plain-text part
    user_id: Mapped[int | None] = mapped_column(Integer, index=True)         # the customer it is about (settings links)
    pref: Mapped[str | None] = mapped_column(String(16))                     # expiry | signin | service: can be unsubscribed
    next_try_at: Mapped[datetime | None] = mapped_column(TS)                 # after a temporary failure: not before


class MailSuppression(Base):
    """Addresses we no longer write to: the receiving server said the mailbox does not exist (hard bounce), or an
    admin added them. Verification codes and admin alerts still go out."""
    __tablename__ = 'mail_suppression'
    email: Mapped[str] = mapped_column(String(254), primary_key=True)        # lower case
    reason: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(16), default='bounce')        # bounce | manual
    created_at: Mapped[datetime] = mapped_column(TS, default=now)


class Invoice(Base):
    """A numbered receipt for money received: a paid order (kind order), a paid card order (kind card) or a top-up (kind
    topup). Numbers run without gaps per year (receipts.next_no). The customer's billing details are copied in when it is issued."""
    __tablename__ = 'invoices'
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[str] = mapped_column(String(32), unique=True, index=True)    # MY-2026-000001
    kind: Mapped[str] = mapped_column(String(8))                            # order | card | topup
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey('orders.id'), unique=True)
    card_order_id: Mapped[int | None] = mapped_column(ForeignKey('card_orders.id'), unique=True)
    topup_id: Mapped[int | None] = mapped_column(ForeignKey('topups.id'), unique=True)
    amount: Mapped[int] = mapped_column(BigInteger)                         # US cents received
    billing: Mapped[dict | None] = mapped_column(JSON)                      # {name, company, tax_id, address, email}
    seller: Mapped[dict | None] = mapped_column(JSON)                       # our company details at the time
    issued_at: Mapped[datetime] = mapped_column(TS, default=now)

    user: Mapped[User] = relationship()
    order: Mapped[Order | None] = relationship()
    card_order: Mapped['CardOrder | None'] = relationship()
    topup: Mapped['TopUp | None'] = relationship()


class Webhook(Base):
    """An address of a reseller's server that receives events (order paid, Mac ready, renewed, expiring ...).
    Each request is signed with the endpoint's secret (webhooks.sign)."""
    __tablename__ = 'webhooks'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    url: Mapped[str] = mapped_column(String(500))
    secret: Mapped[str] = mapped_column(Text)                               # encrypted
    events: Mapped[list] = mapped_column(JSON, default=list)                # empty = all
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    disabled_reason: Mapped[str | None] = mapped_column(String(200))
    fails: Mapped[int] = mapped_column(Integer, default=0)                  # deliveries failed in a row
    last_ok_at: Mapped[datetime | None] = mapped_column(TS)
    last_error: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)

    user: Mapped[User] = relationship()


class WebhookDelivery(Base):
    """One event for one endpoint. queued -> sent, or retried with growing pauses until failed."""
    __tablename__ = 'webhook_deliveries'
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    webhook_id: Mapped[int] = mapped_column(ForeignKey('webhooks.id', ondelete='CASCADE'), index=True)
    event_id: Mapped[str] = mapped_column(String(40))
    event: Mapped[str] = mapped_column(String(40))
    payload: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12), default='queued')       # queued | sent | failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    replays: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    lease_id: Mapped[str | None] = mapped_column(String(32))
    next_at: Mapped[datetime] = mapped_column(TS, default=now)
    response_code: Mapped[int | None] = mapped_column(Integer)
    error: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    sent_at: Mapped[datetime | None] = mapped_column(TS)

    webhook: Mapped[Webhook] = relationship()

    __table_args__ = (Index('ix_webhook_deliveries_due', 'status', 'next_at'),
                      UniqueConstraint('webhook_id', 'event_id', name='uq_webhook_delivery_event'))


# ---------- digital cards (gift cards, game cards) sold with automatic delivery ----------

DEFAULT_CARD_PRODUCT_CATEGORY = 'other'
CARD_PRODUCT_CATEGORIES = ('membership', 'gift_card', DEFAULT_CARD_PRODUCT_CATEGORY)


class CardProduct(Base):
    """A card the shop sells, e.g. "Steam Wallet card, US". Its face values are CardSku rows. Names and texts are kept in
    Chinese and English; the eight other site languages show the English ones."""
    __tablename__ = 'card_products'
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True)               # in the page address: /<lang>/cards/steam-us/
    category: Mapped[str] = mapped_column(String(16), default=DEFAULT_CARD_PRODUCT_CATEGORY, server_default=DEFAULT_CARD_PRODUCT_CATEGORY)
    # How the shop shows it off. featured: one of the main products (the Claude memberships): shown on the home page
    # and at the top of the shop. badge: the small label on its tile, one of BADGES (the pages word it in ten languages).
    featured: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    badge: Mapped[str | None] = mapped_column(String(12))                   # new | hot | sale | pick
    brand: Mapped[str] = mapped_column(String(60))                          # groups the shop page, e.g. Steam
    name: Mapped[str] = mapped_column(String(120))
    name_en: Mapped[str] = mapped_column(String(120))
    region: Mapped[str | None] = mapped_column(String(80))                  # where the card can be redeemed
    region_en: Mapped[str | None] = mapped_column(String(80))
    intro: Mapped[str | None] = mapped_column(Text)
    intro_en: Mapped[str | None] = mapped_column(Text)
    howto: Mapped[str | None] = mapped_column(Text)                         # how to redeem, one step per line
    howto_en: Mapped[str | None] = mapped_column(Text)
    pay_methods: Mapped[str | None] = mapped_column(String(40))             # comma list; empty: every method the shop offers
    daily_limit: Mapped[int] = mapped_column(Integer, default=0, server_default='0')     # US cents per account per 24 h, 0: none
    new_user_limit: Mapped[int] = mapped_column(Integer, default=0, server_default='0')  # the same for accounts under 3 days old
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default='true')
    sort: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    updated_at: Mapped[datetime | None] = mapped_column(TS, default=now, onupdate=now)   # the product page's date in the sitemap

    skus: Mapped[list['CardSku']] = relationship(back_populates='product', order_by='(CardSku.sort, CardSku.price)')
    texts: Mapped[list['CardProductText']] = relationship(back_populates='product', cascade='all, delete-orphan')
    __table_args__ = (CheckConstraint(category.in_(CARD_PRODUCT_CATEGORIES), name='ck_card_products_category'),)


class CardProductText(Base):
    """What a product's page says in one of the ten site languages. Chinese (zh-CN) and English are required; a language
    without its own text shows English (Traditional Chinese shows Simplified Chinese). name/region/intro/howto of zh-CN
    and en are also written to the product's own columns, which orders, emails and the back office lists use."""
    __tablename__ = 'card_product_texts'
    __table_args__ = (UniqueConstraint('product_id', 'lang'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey('card_products.id', ondelete='CASCADE'), index=True)
    lang: Mapped[str] = mapped_column(String(8))                            # zh-CN, zh-TW, en, ja, ko, es, fr, de, pt, ru
    name: Mapped[str | None] = mapped_column(String(120))
    region: Mapped[str | None] = mapped_column(String(80))                  # where it works, under the name
    intro: Mapped[str | None] = mapped_column(Text)                         # one or two sentences under the name
    highlights: Mapped[str | None] = mapped_column(Text)                    # selling points, one per line (up to four)
    body: Mapped[str | None] = mapped_column(Text)                          # the full description, simple Markdown (see richtext)
    howto: Mapped[str | None] = mapped_column(Text)                         # how to redeem, one step per line
    notes: Mapped[str | None] = mapped_column(Text)                         # before you buy, one point per line
    faq: Mapped[str | None] = mapped_column(Text)                           # question on one line, answer below, blank line between
    seo_title: Mapped[str | None] = mapped_column(String(120))              # empty: made from the name
    seo_desc: Mapped[str | None] = mapped_column(String(300))               # empty: made from the intro
    updated_at: Mapped[datetime] = mapped_column(TS, default=now, onupdate=now)

    product: Mapped['CardProduct'] = relationship(back_populates='texts')


class CardSku(Base):
    """One option of a product (a membership's length, a card's face value), with its own price and stock."""
    __tablename__ = 'card_skus'
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey('card_products.id', ondelete='CASCADE'), index=True)
    label: Mapped[str] = mapped_column(String(60))                          # as the Chinese pages show it, e.g. 1 个月 or $10
    label_en: Mapped[str | None] = mapped_column(String(60), nullable=True)   # for every other language, e.g. 1 month; empty = the same text
    price: Mapped[int] = mapped_column(Integer)                             # US cents per card
    max_qty: Mapped[int] = mapped_column(Integer, default=10, server_default='10')   # per order
    low_stock: Mapped[int] = mapped_column(Integer, default=5, server_default='5')   # a Telegram alert at or below this
    ship_hours: Mapped[int] = mapped_column(Integer, default=72, server_default='72')  # a pre-order is delivered within
    preorder: Mapped[bool] = mapped_column(Boolean, default=True, server_default='true')  # may be bought when out of stock
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default='true')
    sort: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    low_alerted: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')

    product: Mapped[CardProduct] = relationship(back_populates='skus')


class CardBatch(Base):
    """One import of card codes: how many, what they cost, who added them."""
    __tablename__ = 'card_batches'
    id: Mapped[int] = mapped_column(primary_key=True)
    sku_id: Mapped[int] = mapped_column(ForeignKey('card_skus.id'), index=True)
    count: Mapped[int] = mapped_column(Integer)
    cost: Mapped[int] = mapped_column(Integer, default=0)                   # US cents per card
    note: Mapped[str | None] = mapped_column(Text)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)

    sku: Mapped[CardSku] = relationship()
    actor: Mapped['User | None'] = relationship()


class CardCode(Base):
    """One card. The code is stored encrypted (FERNET_KEY); fingerprint is a keyed hash of it, so the same card can never
    be imported twice and the code itself is never stored in the clear.
    available -> held (an unpaid order keeps it for UNPAID_MINUTES) -> sold, or void (taken out of sale)."""
    __tablename__ = 'card_codes'
    id: Mapped[int] = mapped_column(primary_key=True)
    sku_id: Mapped[int] = mapped_column(ForeignKey('card_skus.id'), index=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey('card_batches.id'), index=True)
    secret: Mapped[str] = mapped_column(Text)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(12), default='available', index=True)   # available | held | sold | void
    order_id: Mapped[int | None] = mapped_column(ForeignKey('card_orders.id'), index=True)
    held_until: Mapped[datetime | None] = mapped_column(TS)
    sold_at: Mapped[datetime | None] = mapped_column(TS)
    void_reason: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(TS, default=now)

    batch: Mapped[CardBatch] = relationship()

    __table_args__ = (Index('ix_card_codes_sku_status', 'sku_id', 'status'),)


class CardOrder(Base):
    """A card purchase, numbered CD…. Paid like a Mac order (balance, Alipay, USDT). Out of stock it waits as a pre-order
    and gets its cards, oldest payment first, as soon as codes are imported."""
    __tablename__ = 'card_orders'
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    sku_id: Mapped[int] = mapped_column(ForeignKey('card_skus.id'), index=True)
    product_name: Mapped[str] = mapped_column(String(120))                  # names as they were when ordered
    product_name_en: Mapped[str] = mapped_column(String(120))
    sku_label: Mapped[str] = mapped_column(String(60))
    sku_label_en: Mapped[str | None] = mapped_column(String(60), nullable=True)
    qty: Mapped[int] = mapped_column(Integer)
    price: Mapped[int] = mapped_column(Integer)                             # US cents per card
    total: Mapped[int] = mapped_column(Integer)
    cost: Mapped[int] = mapped_column(Integer, default=0, server_default='0')   # what the delivered cards cost us
    rate: Mapped[str] = mapped_column(String(16))
    total_cny: Mapped[int] = mapped_column(BigInteger, default=0)
    lang: Mapped[str] = mapped_column(String(8), default='en')
    pay_method: Mapped[str] = mapped_column(String(16))                     # balance | alipay | usdt
    pay_ref: Mapped[str | None] = mapped_column(String(64))
    pay_url: Mapped[str | None] = mapped_column(Text)
    pay_expires: Mapped[datetime | None] = mapped_column(TS)
    pay_attempt: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    pay_refs: Mapped[str | None] = mapped_column(Text)
    guest: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')     # placed without signing in
    contact: Mapped[str | None] = mapped_column(String(120))                # WeChat or Telegram, given at a checkout without an account
    status: Mapped[str] = mapped_column(String(16), default='unpaid', index=True)   # unpaid | cancelled | preorder | delivered | refunded
    trade_no: Mapped[str | None] = mapped_column(String(64))
    pay_raw: Mapped[dict | None] = mapped_column(JSON)
    refund_amount: Mapped[int | None] = mapped_column(BigInteger)
    refund_ref: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)                          # back-office note, never shown to the customer
    created_at: Mapped[datetime] = mapped_column(TS, default=now, index=True)
    paid_at: Mapped[datetime | None] = mapped_column(TS, index=True)
    delivered_at: Mapped[datetime | None] = mapped_column(TS)
    deadline_at: Mapped[datetime | None] = mapped_column(TS)                # pre-orders: delivery promised by
    alerted: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    revealed_at: Mapped[datetime | None] = mapped_column(TS)                # first time the customer showed the codes
    api_key_id: Mapped[int | None] = mapped_column(ForeignKey('api_keys.id'))   # bought through the API with this key
    idempotency_key: Mapped[str | None] = mapped_column(String(64))         # API clients: retrying the same request never buys twice
    idempotency_hash: Mapped[str | None] = mapped_column(String(64))        # sha256 of that request, so a different request with the key is refused
    reference: Mapped[str | None] = mapped_column(String(64))               # API clients: their own id for the purchase

    __table_args__ = (UniqueConstraint('user_id', 'idempotency_key', name='uq_card_orders_user_idempotency'),
                      Index('ix_card_orders_user_reference', 'user_id', 'reference'))

    user: Mapped['User'] = relationship()
    sku: Mapped[CardSku] = relationship()
    codes: Mapped[list[CardCode]] = relationship(primaryjoin='and_(CardCode.order_id == CardOrder.id, CardCode.status == "sold")',
                                                 viewonly=True, order_by='CardCode.id')


UniqueConstraint  # re-exported for migrations
