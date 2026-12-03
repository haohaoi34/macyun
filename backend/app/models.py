"""Database tables. Money is stored in integer US cents; the CNY amount actually charged is stored in fen."""
from datetime import datetime, timezone

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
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
    status: Mapped[str] = mapped_column(String(16), default='active')      # active | disabled
    lang: Mapped[str] = mapped_column(String(8), default='en')
    contact: Mapped[str | None] = mapped_column(String(120))               # WeChat ID or Telegram, from the last order
    note: Mapped[str | None] = mapped_column(Text)                          # internal note, admins only
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    last_login_at: Mapped[datetime | None] = mapped_column(TS)
    totp_secret: Mapped[str | None] = mapped_column(Text)                   # two-step sign-in for admins, encrypted
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default='false')
    totp_last: Mapped[int | None] = mapped_column(BigInteger)               # last time step used, blocks replays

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
    ip: Mapped[str | None] = mapped_column(String(64))
    ssh_user: Mapped[str | None] = mapped_column(String(64))
    ssh_password: Mapped[str | None] = mapped_column(Text)
    uu_code: Mapped[str | None] = mapped_column(String(64))                 # UU 远程 device code
    uu_password: Mapped[str | None] = mapped_column(Text)
    sunlogin_id: Mapped[str | None] = mapped_column(String(64))             # 向日葵 识别码
    sunlogin_code: Mapped[str | None] = mapped_column(Text)                 # 向日葵 验证码 / 访问密码
    status: Mapped[str] = mapped_column(String(16), default='available')    # available | rented | maintenance | recycle
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    updated_at: Mapped[datetime] = mapped_column(TS, default=now, onupdate=now)

    __table_args__ = (Index('ix_machines_spec', 'model', 'chip', 'cpu', 'gpu', 'memory_gb', 'storage_gb', 'status'),)

    @property
    def spec_key(self):
        return spec_key(self.model, self.chip, self.cpu, self.gpu, self.memory_gb, self.storage_gb)


def spec_key(model, chip, cpu, gpu, memory_gb, storage_gb):
    return '%s|%s|%d|%d|%d|%d' % (model, chip, cpu, gpu, memory_gb, storage_gb)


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
    discount: Mapped[int] = mapped_column(Integer, default=0)               # taken off the machine rent only
    total: Mapped[int] = mapped_column(Integer)                             # US cents due
    rate: Mapped[str] = mapped_column(String(16))                           # CNY per USD used for this order
    total_cny: Mapped[int] = mapped_column(BigInteger)                      # fen actually charged
    pay_method: Mapped[str] = mapped_column(String(16), default='alipay')   # alipay | wxpay
    contact: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default='unpaid', index=True)  # unpaid | cancelled | preorder | delivered | refunded
    trade_no: Mapped[str | None] = mapped_column(String(64))
    pay_raw: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(TS, default=now)
    paid_at: Mapped[datetime | None] = mapped_column(TS)
    delivered_at: Mapped[datetime | None] = mapped_column(TS)
    deadline_at: Mapped[datetime | None] = mapped_column(TS)                # pre-orders: activation promised by
    alerted: Mapped[bool] = mapped_column(Boolean, default=False)           # admin already warned about the deadline

    user: Mapped[User] = relationship(back_populates='orders')
    device: Mapped['Device | None'] = relationship(foreign_keys=[device_id], post_update=True)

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
    created_at: Mapped[datetime] = mapped_column(TS, default=now)

    user: Mapped[User] = relationship(back_populates='devices')
    machine: Mapped[Machine | None] = relationship()
    order: Mapped[Order] = relationship(foreign_keys=[order_id])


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


class AuditLog(Base):
    __tablename__ = 'audit_log'
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str | None] = mapped_column(String(64))
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TS, default=now, index=True)
    actor: Mapped[User | None] = relationship()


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


UniqueConstraint  # re-exported for migrations
