"""Outage compensation. When a rented Mac with the fleet agent was unreachable for at least sla_min_minutes, the
customer gets sla_factor times the downtime added to the rental (rounded up to whole hours), at most sla_cap_hours
per rental in any 30 days. It happens by itself when the Mac reports again; the customer gets an email, resellers a
webhook, the admins a Telegram line. Downtime the customer caused (a restart or reset from the account page) does not
count: those jobs open a maintenance window (machine.alerts['maint_until']).

Admins can also give hours by hand (kind manual) and take a compensation back (the end date moves back)."""
import math
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from . import fleet, mailer, notify, store
from .models import AuditLog, Compensation, Device, Machine, now

WINDOW = {'reboot': 15, 'reset': 120}      # minutes a customer's own restart / reset may take


def _int(db, key, lo, hi):
    try:
        return max(lo, min(hi, int(store.get(db, key))))
    except ValueError:
        return int(store.DEFAULTS[key])


def _factor(db):
    try:
        f = float(store.get(db, 'sla_factor'))
        return f if 0 < f <= 10 else 2.0
    except ValueError:
        return 2.0


def maintenance_window(m: Machine, kind):
    """The customer started a restart or reset: downtime until the window ends is theirs."""
    alerts = dict(m.alerts or {})
    alerts['maint_until'] = (now() + timedelta(minutes=WINDOW.get(kind, 15))).isoformat()
    m.alerts = alerts


def _maint_until(m: Machine):
    try:
        return datetime.fromisoformat((m.alerts or {}).get('maint_until') or '')
    except ValueError:
        return None


def rental_on(db: DB, m: Machine, since):
    """The rental this Mac was serving at `since`: active, or expired after that moment (it ended during the outage)."""
    return db.execute(select(Device).where(Device.machine_id == m.id, Device.status.in_(('active', 'expired')),
                                           Device.ends_at > since).order_by(Device.id.desc()).limit(1).with_for_update()).scalar_one_or_none()


def given_lately(db: DB, d: Device):
    return int(db.execute(select(func.coalesce(func.sum(Compensation.hours), 0)).where(
        Compensation.device_id == d.id, Compensation.revoked_at.is_(None),
        Compensation.created_at > now() - timedelta(days=30))).scalar_one())


def on_recovered(db: DB, m: Machine, last_seen, back_at, maint_until=None):
    """The agent on `m` reported again after being offline since last_seen. Returns the Compensation or None."""
    if store.get(db, 'sla_on') != '1' or not last_seen:
        return None
    start = last_seen
    if maint_until and maint_until > start:
        start = min(maint_until, back_at)
    minutes = int((back_at - start).total_seconds() // 60)
    if minutes < _int(db, 'sla_min_minutes', 5, 1440):
        return None
    d = rental_on(db, m, start)
    if d is None:
        return None
    hours = math.ceil(minutes * _factor(db) / 60)
    hours = min(hours, _int(db, 'sla_cap_hours', 1, 2160) - given_lately(db, d))
    if hours <= 0:
        notify.alert(db, '<b>故障补偿已达上限</b>\n机器 %s 离线 %d 分钟，客户 %s 这 30 天的补偿已用满，这次没有再补。' % (
            notify.e(m.label), minutes, notify.e(d.user.email)))
        return None
    return give(db, d, hours, 'outage', machine=m, outage_from=start, outage_to=back_at, minutes=minutes)


def give(db: DB, d: Device, hours, kind, machine=None, outage_from=None, outage_to=None, minutes=0, note=None, actor_id=None):
    """Add `hours` to the rental, record it and tell the customer."""
    from . import webhooks
    before = d.ends_at
    d.ends_at = (d.ends_at or now()) + timedelta(hours=hours)
    d.reminded_days = None
    m = machine or d.machine
    if d.status == 'expired' and d.ends_at > now() and d.machine_id:
        d.status = 'active'                                # the outage ate the last hours of the rental: open it again
        fleet.unlock(db, d.machine, 'extended', actor_id)
    c = Compensation(device_id=d.id, user_id=d.user_id, machine_id=m.id if m else None, kind=kind, outage_from=outage_from,
                     outage_to=outage_to, minutes=minutes, hours=hours, ends_before=before, ends_after=d.ends_at,
                     note=(note or '')[:200] or None, actor_id=actor_id)
    db.add(c)
    db.add(AuditLog(actor_id=actor_id, action='sla_compensated' if kind == 'outage' else 'compensation_manual',
                    target='device:%d' % d.id, detail='+%d 小时%s' % (hours, '（离线 %d 分钟）' % minutes if minutes else '')))
    db.flush()
    mailer.send_compensated(db, d, c)
    webhooks.emit(db, d.user_id, 'device.compensated', webhooks.device_data(d, compensation=c))
    notify.alert(db, '<b>故障补偿</b>\n客户：%s\n设备 #%d%s\n补偿 %d 小时，新的到期时间 %s' % (
        notify.e(d.user.email), d.id, '（%s 离线 %d 分钟）' % (notify.e(m.label), minutes) if kind == 'outage' and m else '',
        hours, mailer.datetime_('zh-CN', d.ends_at)))
    return c


def revoke(db: DB, c: Compensation, actor_id):
    """Take a compensation back: the end date moves back by its hours (never before now)."""
    if c.revoked_at:
        return False
    d = db.execute(select(Device).where(Device.id == c.device_id).with_for_update()).scalar_one()
    d.ends_at = max(now(), d.ends_at - timedelta(hours=c.hours))
    c.revoked_at = now()
    db.add(AuditLog(actor_id=actor_id, action='compensation_revoke', target='device:%d' % d.id, detail='-%d 小时' % c.hours))
    return True


def recent(db: DB, d: Device, limit=5):
    return db.execute(select(Compensation).where(Compensation.device_id == d.id, Compensation.revoked_at.is_(None))
                      .order_by(Compensation.id.desc()).limit(limit)).scalars().all()
