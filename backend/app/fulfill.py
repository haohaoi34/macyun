"""Automatic delivery. When an order is paid, a free machine of exactly the ordered configuration is assigned at
once and its remote-access details appear under My Devices. With no machine in stock the order becomes a
pre-order: it gets the next matching machine an admin adds (oldest pre-order first), and the admin is reminded
before the promised time runs out."""
import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from . import mailer
from .config import settings
from .models import AuditLog, Device, DiscountCode, Machine, Order, now

log = logging.getLogger('macyun.fulfill')


def add_months(dt, months):
    m = dt.month - 1 + months
    y, m = dt.year + m // 12, m % 12 + 1
    import calendar
    day = min(dt.day, calendar.monthrange(y, m)[1])
    return dt.replace(year=y, month=m, day=day)


def free_machine(db: DB, o):
    """Lock and return one available machine with the exact configuration, or None. o: an Order or Device."""
    q = (select(Machine).where(Machine.status == 'available', Machine.model == o.model, Machine.chip == o.chip,
                               Machine.cpu == o.cpu, Machine.gpu == o.gpu, Machine.memory_gb == o.memory_gb,
                               Machine.storage_gb == o.storage_gb)
         .order_by(Machine.id).limit(1))
    if db.bind.dialect.name == 'postgresql':
        q = q.with_for_update(skip_locked=True)
    return db.execute(q).scalar_one_or_none()


def assign(db: DB, device: Device, machine: Machine):
    order = device.order
    machine.status = 'rented'
    device.machine_id = machine.id
    device.machine = machine
    device.status = 'active'
    device.starts_at = now()
    device.ends_at = add_months(device.starts_at, order.months)
    order.status = 'delivered'
    order.delivered_at = device.starts_at
    db.add(AuditLog(action='auto_assign', target=order.no, detail='machine #%d %s' % (machine.id, machine.label)))
    db.flush()          # the session does not autoflush: write 'rented' now so the next lookup cannot pick this machine again
    mailer.send_delivered(order)


def on_paid(db: DB, order: Order, trade_no: str, raw: dict):
    """Called once per order when the payment gateway confirms it. Idempotent: the caller holds a row lock."""
    if order.status != 'unpaid':
        return False
    order.paid_at = now()
    order.trade_no = trade_no
    order.pay_raw = raw
    if order.discount_code:
        d = db.execute(select(DiscountCode).where(DiscountCode.code == order.discount_code).with_for_update()).scalar_one_or_none()
        if d:
            d.used_count += 1
    if order.kind == 'renew':
        dev = order.device
        start = max(dev.ends_at or now(), now())
        dev.ends_at = add_months(start, order.months)
        if dev.status == 'expired' and dev.machine_id:
            dev.status = 'active'
        order.status = 'delivered'
        order.delivered_at = now()
        db.add(AuditLog(action='renewed', target=order.no, detail='device #%d until %s' % (dev.id, dev.ends_at.date())))
        mailer.send_renewed(order)
        return True
    dev = Device(user_id=order.user_id, order_id=order.id, model=order.model, chip=order.chip, cpu=order.cpu, gpu=order.gpu,
                 memory_gb=order.memory_gb, storage_gb=order.storage_gb, status='pending',
                 ai=[{'provider': a['provider'], 'tier': a['tier'], 'brand': a['brand'], 'name': a['name'], 'split': a.get('split'),
                      'official': a['official'], 'guard': a['guard'], 'status': 'pending'} for a in order.ai])
    dev.order = order
    db.add(dev)
    order.device = dev
    db.flush()
    machine = free_machine(db, order)
    if machine:
        assign(db, dev, machine)
    else:
        order.status = 'preorder'
        order.deadline_at = order.paid_at + timedelta(hours=settings.preorder_hours)
        db.add(AuditLog(action='preorder', target=order.no, detail=order.spec_key))
        mailer.send_preorder(order)
    mailer.notify_admin_paid(order)
    return True


def serve_preorders(db: DB, limit=50):
    """Give newly available machines to waiting pre-orders, oldest first. Returns how many were delivered."""
    waiting = db.execute(select(Order).where(Order.status == 'preorder').order_by(Order.paid_at).limit(limit)).scalars().all()
    done = 0
    for order in waiting:
        dev = order.device
        if dev is None or dev.status != 'pending':
            continue
        m = free_machine(db, order)
        if m:
            assign(db, dev, m)
            done += 1
    return done


def manual_assign(db: DB, order: Order, machine: Machine, actor_id):
    if order.status != 'preorder' or not order.device or machine.status != 'available':
        raise ValueError('cannot_assign')
    assign(db, order.device, machine)
    db.add(AuditLog(actor_id=actor_id, action='manual_assign', target=order.no, detail='machine #%d' % machine.id))


def cancel_stale(db: DB):
    """Unpaid orders are cancelled after UNPAID_MINUTES."""
    cutoff = now() - timedelta(minutes=settings.unpaid_minutes)
    rows = db.execute(select(Order).where(Order.status == 'unpaid', Order.created_at < cutoff)).scalars().all()
    for o in rows:
        o.status = 'cancelled'
    return len(rows)


def expire(db: DB):
    """Mark devices past their end date as expired; after the retention period, release the machine for wiping."""
    t = now()
    n = 0
    for d in db.execute(select(Device).where(Device.status == 'active', Device.ends_at < t)).scalars().all():
        d.status = 'expired'
        db.add(AuditLog(action='expired', target='device:%d' % d.id))
        n += 1
    cutoff = t - timedelta(days=settings.retention_days)
    for d in db.execute(select(Device).where(Device.status == 'expired', Device.ends_at < cutoff)).scalars().all():
        d.status = 'released'
        if d.machine:
            d.machine.status = 'recycle'     # an admin wipes it, then marks it available again
        db.add(AuditLog(action='released', target='device:%d' % d.id))
        n += 1
    return n


def warn_deadlines(db: DB):
    """Tell the admin about pre-orders with less than 12 hours left."""
    soon = now() + timedelta(hours=12)
    rows = db.execute(select(Order).where(Order.status == 'preorder', Order.alerted.is_(False), Order.deadline_at < soon)).scalars().all()
    for o in rows:
        o.alerted = True
        mailer.notify_admin_deadline(o)
    return len(rows)
