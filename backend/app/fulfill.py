"""Automatic delivery. When an order is paid, a free machine of exactly the ordered configuration is assigned at
once and its remote-access details appear under My Devices. With no machine in stock the order becomes a
pre-order: it gets the next matching machine an admin adds (oldest pre-order first), and the admin is reminded
before the promised time runs out."""
import logging
from datetime import timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session as DB

from . import fleet, mailer, notify, receipts, webhooks
from .config import settings
from .models import AuditLog, Device, DiscountCode, Machine, Order, now

log = logging.getLogger('macyun.fulfill')


class FulfillmentError(ValueError):
    pass


def add_months(dt, months):
    m = dt.month - 1 + months
    y, m = dt.year + m // 12, m % 12 + 1
    import calendar
    day = min(dt.day, calendar.monthrange(y, m)[1])
    return dt.replace(year=y, month=m, day=day)


def free_machine(db: DB, o):
    """Lock and return one available machine with the exact configuration, or None. o: an Order or Device.
    Machines with the fleet agent must also be online with remote access open (fleet.deliverable)."""
    q = (select(Machine).where(fleet.deliverable(db), Machine.model == o.model, Machine.chip == o.chip,
                               Machine.cpu == o.cpu, Machine.gpu == o.gpu, Machine.memory_gb == o.memory_gb,
                               Machine.storage_gb == o.storage_gb)
         .order_by(Machine.id).limit(1))
    if db.bind.dialect.name == 'postgresql':
        q = q.with_for_update(skip_locked=True)
    return db.execute(q).scalar_one_or_none()


def assign(db: DB, device: Device, machine: Machine):
    order = device.order
    was_preorder = order.status == 'preorder'
    machine.status = 'rented'
    device.machine_id = machine.id
    device.machine = machine
    device.status = 'active'
    device.starts_at = now()
    device.ends_at = add_months(device.starts_at, order.months)
    order.status = 'delivered'
    order.delivered_at = device.starts_at
    order.machine_id = machine.id
    db.add(AuditLog(action='auto_assign', target=order.no, detail='machine #%d %s' % (machine.id, machine.label)))
    db.flush()          # the session does not autoflush: write 'rented' now so the next lookup cannot pick this machine again
    mailer.send_delivered(order, preorder=was_preorder)
    webhooks.emit(db, order.user_id, 'device.ready', webhooks.device_data(device))
    if was_preorder:
        notify.preorder_assigned(order, machine)
    if free_machine(db, order) is None:            # that was the last one: new orders of this configuration wait now
        notify.alert(db, '<b>这个配置没有现货了</b>\n%s %s · %dGB · %dGB\n之后的订单会变成预定，请补货（添加机器或给新 Mac 装代理）。' % (
            order.model, order.chip, order.memory_gb, order.storage_gb))


def on_paid(db: DB, order: Order, trade_no: str, raw: dict):
    """Called once per order when the payment gateway confirms it. Idempotent: the caller holds a row lock."""
    if order.status != 'unpaid':
        return False
    discount = None
    if order.discount_code:
        discount = db.execute(select(DiscountCode).where(DiscountCode.code == order.discount_code)
                              .with_for_update().execution_options(populate_existing=True)).scalar_one_or_none()
    if order.kind == 'renew':
        dev = db.execute(select(Device).where(Device.id == order.device_id).with_for_update()
                         .execution_options(populate_existing=True)).scalar_one_or_none()
        if dev is None or dev.user_id != order.user_id or dev.status not in ('active', 'expired') or not dev.machine_id:
            raise FulfillmentError('cannot_renew')
    order.paid_at = now()
    order.trade_no = trade_no
    order.pay_raw = raw
    receipts.issue_order(db, order)
    if discount:
        discount.used_count += 1
    if order.kind == 'renew':
        start = max(dev.ends_at or now(), now())
        dev.ends_at = add_months(start, order.months)
        dev.reminded_days = None                 # reminders start over for the new end date
        if dev.status == 'expired' and dev.machine_id:
            dev.status = 'active'
            fleet.unlock(db, dev.machine, 'renewed')        # remote access was closed at expiry
        order.status = 'delivered'
        order.delivered_at = now()
        order.machine_id = dev.machine_id
        db.add(AuditLog(action='renewed', target=order.no, detail='device #%d until %s' % (dev.id, dev.ends_at.date())))
        mailer.send_renewed(order)
        notify.order_paid(order)
        webhooks.emit(db, order.user_id, 'order.paid', webhooks.order_data(order))
        webhooks.emit(db, order.user_id, 'device.renewed', webhooks.device_data(dev))
        return True
    dev = Device(user_id=order.user_id, order_id=order.id, model=order.model, chip=order.chip, cpu=order.cpu, gpu=order.gpu,
                 memory_gb=order.memory_gb, storage_gb=order.storage_gb, status='pending',
                 ai=[{'provider': a['provider'], 'tier': a['tier'], 'brand': a['brand'], 'name': a['name'], 'split': a.get('split'),
                      'official': a['official'], 'guard': a['guard'], 'status': 'pending'} for a in order.ai])
    dev.order = order
    db.add(dev)
    order.device = dev
    db.flush()
    machine = getattr(order, 'preferred_machine', None) or free_machine(db, order)    # give_machine picks one
    if machine:
        assign(db, dev, machine)
    else:
        order.status = 'preorder'
        order.deadline_at = order.paid_at + timedelta(hours=settings.preorder_hours)
        db.add(AuditLog(action='preorder', target=order.no, detail=order.spec_key))
        mailer.send_preorder(order)
    mailer.notify_admin_paid(order)
    notify.order_paid(order)
    webhooks.emit(db, order.user_id, 'order.paid', webhooks.order_data(order))
    return True


def serve_preorders(db: DB, limit=50):
    """Give newly available machines to waiting pre-orders, oldest first. Returns how many were delivered."""
    waiting = db.execute(select(Order).where(Order.status == 'preorder').order_by(Order.paid_at, Order.id)
                         .limit(limit).with_for_update(skip_locked=True)
                         .execution_options(populate_existing=True)).scalars().all()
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


class GiveError(Exception):
    pass


def give_machine(db: DB, user, machine: Machine, months, charge, remark, actor):
    """An admin hands one particular machine to a customer: charged to the balance (price list and the customer's own
    discount), paid outside the site (recorded at the list price), or free. Returns the delivered order."""
    from fastapi import HTTPException
    from . import billing, pricing, store
    from .api.shop import SpecIn, new_no, priced
    s = SpecIn(model=machine.model, chip=machine.chip, cpu=machine.cpu, gpu=machine.gpu, memory_gb=machine.memory_gb,
               storage_gb=machine.storage_gb, months=months, ai={})
    try:
        q, _, _ = priced(db, s, user if charge == 'balance' else None)
    except HTTPException:
        if charge != 'free':
            raise GiveError('这台机器的配置不在价目表里，只能选「不收费」，或者先改机器配置')
        q = {'machine_monthly': 0, 'rent': 0, 'discount': 0, 'discount_source': None, 'ai_discount': 0, 'total': 0}
    if charge == 'free':
        q = dict(q, rent=0, discount=0, discount_source=None, ai_discount=0, total=0)
    o = Order(no=new_no(db), user_id=user.id, kind='new', lang=user.lang, model=machine.model, chip=machine.chip, cpu=machine.cpu,
              gpu=machine.gpu, memory_gb=machine.memory_gb, storage_gb=machine.storage_gb, months=months, ai=[],
              machine_monthly=q['machine_monthly'], ai_monthly=0, rent=q['rent'], discount=q['discount'],
              discount_source=q['discount_source'], ai_discount=0, total=q['total'], rate=str(store.rate(db)), total_cny=0,
              pay_method='balance' if charge == 'balance' else 'manual', note=remark or None)
    o.user = user
    db.add(o)
    db.flush()
    o.preferred_machine = machine
    if charge == 'balance' and o.total > 0:
        u = billing.lock(db, user.id)
        try:
            billing.pay_with_balance(db, u, o)
        except billing.BillingError as e:
            raise GiveError({'insufficient_funds': '客户的余额和欠费额度不够 %s' % _usd_txt(o.total),
                             'account_overdue': '客户有逾期未补的欠费'}.get(e.code, '不能从余额扣款：%s' % e.code))
    else:
        on_paid(db, o, 'ADMIN-%d' % actor.id, {'by': actor.email, 'charge': charge, 'remark': remark})
    if o.status != 'delivered' or o.device.machine_id != machine.id:
        raise GiveError('这台机器没能分配，请刷新后重试')
    return o


def _usd_txt(c):
    return 'US$%.2f' % (c / 100)


def manual_assign(db: DB, order: Order, machine: Machine, actor_id):
    if order.status != 'preorder' or not order.device or machine.status != 'available':
        raise ValueError('cannot_assign')
    assign(db, order.device, machine)
    db.add(AuditLog(actor_id=actor_id, action='manual_assign', target=order.no, detail='machine #%d' % machine.id))


def remind_unpaid(db: DB):
    """Halfway through the payment window, one reminder with the payment link (not for orders placed without an account)."""
    t = now()
    cutoff = t - timedelta(minutes=settings.unpaid_minutes / 2)
    deadline = t - timedelta(minutes=settings.unpaid_minutes)
    rows = db.execute(select(Order).where(Order.status == 'unpaid', Order.pay_reminded.is_(False),
                                         Order.created_at >= deadline, Order.created_at < cutoff)
                      .with_for_update(skip_locked=True).execution_options(populate_existing=True)).scalars().all()
    for o in rows:
        o.pay_reminded = True
        if not o.guest:                 # an unpaid guest order: nobody confirmed the address, so no email about it
            mailer.send_unpaid(db, o)
    return len(rows)


def cancel_stale(db: DB):
    """Unpaid orders are cancelled after UNPAID_MINUTES, and the customer is told nothing was charged."""
    cutoff = now() - timedelta(minutes=settings.unpaid_minutes)
    rows = db.execute(update(Order).where(Order.status == 'unpaid', Order.created_at < cutoff)
                      .values(status='cancelled').returning(Order)).scalars().all()
    for o in rows:
        if not o.guest:
            mailer.send_cancelled(db, o)
    return len(rows)


def release_machine(machine, status='recycle', db=None, reason='released', actor_id=None):
    """A machine a customer has had: it must be wiped and get new passwords before anyone else rents it.
    With the fleet agent, remote access is closed at once (job `lock`)."""
    if machine:
        machine.status = status
        machine.dirty = True
        machine.released_at = now()
        if db is not None and machine.access != 'locked':
            fleet.lock(db, machine, reason, actor_id)


def expire(db: DB):
    """Mark devices past their end date as expired; after the retention period, release the machine for wiping."""
    t = now()
    n = 0
    for d in db.execute(select(Device).where(Device.status == 'active', Device.ends_at < t)
                        .with_for_update(skip_locked=True).execution_options(populate_existing=True)).scalars().all():
        d.status = 'expired'
        d.reminded_days = 0
        d.wipe_warned = False
        fleet.lock(db, d.machine, 'expired')               # the agent closes remote access and replaces the UU code
        db.add(AuditLog(action='expired', target='device:%d' % d.id))
        mailer.send_expiry(db, d, expired=True)
        webhooks.emit(db, d.user_id, 'device.expired', webhooks.device_data(d))
        m = d.machine
        notify.alert(db, '<b>设备到期</b>\n客户：%s\n机器：%s（IP %s）\n网站已停止显示连接信息，但机器本身还能连上。请修改这台机器的登录密码和远程控制密码，或者断开它的网络。数据会保留到 %s。' % (
            notify.e(d.user.email), notify.e(m.label if m else '—'), notify.e((m.ip if m else '') or '—'),
            mailer.datetime_('zh-CN', d.ends_at + timedelta(days=settings.retention_days))))
        n += 1
    cutoff = t - timedelta(days=settings.retention_days)
    for d in db.execute(select(Device).where(Device.status == 'expired', Device.ends_at < cutoff)
                        .with_for_update(skip_locked=True).execution_options(populate_existing=True)).scalars().all():
        d.status = 'released'
        release_machine(d.machine, db=db)   # wiped (or re-installed with the agent) before anyone else rents it
        db.add(AuditLog(action='released', target='device:%d' % d.id))
        mailer.send_released(db, d)
        webhooks.emit(db, d.user_id, 'device.released', webhooks.device_data(d))
        n += 1
    return n


def warn_wipe(db: DB):
    """About a day before an ended rental's data is erased (RETENTION_DAYS after the end), the last reminder."""
    if settings.retention_days < 2:
        return 0
    cutoff = now() - timedelta(days=settings.retention_days - 1)
    rows = db.execute(select(Device).where(Device.status == 'expired', Device.wipe_warned.is_(False), Device.ends_at < cutoff)).scalars().all()
    for d in rows:
        d.wipe_warned = True
        mailer.send_wipe_soon(db, d)
    return len(rows)


REMIND_DAYS = (7, 3, 1)


def remind_expiring(db: DB):
    """Email customers 7, 3 and 1 days before a rental ends (each reminder once; a renewal starts them over)."""
    t = now()
    rows = db.execute(select(Device).where(Device.status == 'active', Device.ends_at > t,
                                           Device.ends_at < t + timedelta(days=max(REMIND_DAYS)))).scalars().all()
    n = 0
    for d in rows:
        left = (d.ends_at - t).total_seconds() / 86400
        due = min((x for x in REMIND_DAYS if left <= x), default=None)
        if due is None or (d.reminded_days is not None and d.reminded_days <= due):
            continue
        d.reminded_days = due
        mailer.send_expiry(db, d, expired=False)
        webhooks.emit(db, d.user_id, 'device.expiring', dict(webhooks.device_data(d), days_left=due))
        n += 1
    return n


def warn_deadlines(db: DB):
    """Tell the admin about pre-orders with less than 12 hours left."""
    soon = now() + timedelta(hours=12)
    rows = db.execute(select(Order).where(Order.status == 'preorder', Order.alerted.is_(False), Order.deadline_at < soon)).scalars().all()
    for o in rows:
        o.alerted = True
        mailer.notify_admin_deadline(o)
        notify.alert(db, '<b>预定即将超时</b>\n订单 <code>%s</code>（%s %s）需在 %s 前开通，还没有分配机器。请尽快在「机器库存」添加相同配置的机器。' % (
            o.no, o.model, o.chip, mailer.datetime_('zh-CN', o.deadline_at)))
    late = db.execute(select(Order).where(Order.status == 'preorder', Order.late_notified.is_(False), Order.deadline_at < now())).scalars().all()
    for o in late:
        o.late_notified = True
        mailer.send_preorder_late(db, o)            # apology + how to get a full refund
        notify.alert(db, '<b>预定已超时</b>\n订单 <code>%s</code>（%s %s，%s）过了承诺的开通时间，已发邮件向客户致歉并告知可以全额退款。\n'
                         '有机器后会自动分配；客户要退款时在订单页点「退款」。' % (o.no, o.model, o.chip, notify.e(o.user.email)))
    return len(rows) + len(late)


AUTO_RENEW_HOURS = 48       # try this long before the end; a failed try is repeated every 12 hours


def auto_renew(db: DB):
    """Rentals with automatic renewal on are renewed for one month from the balance shortly before they end. Returns
    how many were renewed. A failure (no money, overdue debt) is mailed to the customer, at most every 12 hours."""
    from fastapi import HTTPException
    from .api.shop import SpecIn, create_order
    t = now()
    rows = db.execute(select(Device).where(Device.status == 'active', Device.auto_renew.is_(True),
                                           Device.ends_at < t + timedelta(hours=AUTO_RENEW_HOURS),
                                           or_(Device.auto_renew_tried.is_(None), Device.auto_renew_tried < t - timedelta(hours=12)))
                      .order_by(Device.ends_at).limit(50)).scalars().all()
    done = 0
    for d in rows:
        d.auto_renew_tried = t
        ai = {a['provider']: {'tier': a.get('tier'), 'guard': a.get('guard')} for a in d.ai or [] if a.get('tier')}
        s = SpecIn(model=d.model, chip=d.chip, cpu=d.cpu, gpu=d.gpu, memory_gb=d.memory_gb, storage_gb=d.storage_gb, months=1, ai=ai)
        sp = db.begin_nested()
        try:
            o, _ = create_order(db, d.user, s, 'renew', 'balance', d.user.lang, device=d)
            sp.commit()
            d.auto_renew_tried = None            # renewed: a later failure is reported straight away
            db.add(AuditLog(action='auto_renewed', target=o.no, detail='device #%d' % d.id))
            done += 1
        except HTTPException as e:
            sp.rollback()
            reason = {'insufficient_funds': 'funds', 'account_overdue': 'overdue'}.get(e.detail, 'other')
            try:
                from . import pricing
                amount = pricing.quote(d.model, d.chip, d.cpu, d.gpu, d.memory_gb, d.storage_gb, 1, ai)['total']
            except Exception:
                amount = 0
            mailer.send_autorenew(db, d, failed_reason=reason, amount=amount)
            notify.alert(db, '<b>自动续费失败</b>\n客户：%s\n设备 #%d · %s %s，%s 到期\n原因：%s' % (
                notify.e(d.user.email), d.id, d.model, d.chip, mailer.datetime_('zh-CN', d.ends_at),
                {'funds': '余额不足', 'overdue': '欠费逾期'}.get(reason, notify.e(str(e.detail)))))
    return done
