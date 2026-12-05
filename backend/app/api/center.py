"""The customer centre: the overview page, a Mac's own load curves and nickname, two-step sign-in, signed-in devices."""
import base64
import re
from datetime import datetime, timedelta

import segno
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DB

from .. import billing, guest, mailer, optlabel, ratelimit, revenue, totp, twostep
from ..db import get_db
from ..models import (AuditLog, BalanceTxn, CardOrder, Compensation, Device, MachineJob, MachineMetric, MachineMetricHourly, Order, Session, Ticket,
                      TopUp, User, now)
from ..security import check_password, client_ip, require_user, seal, unseal
from .shop import device_json, iso, live_of
from .tickets import unread
from .wallet import wallet_json

router = APIRouter(prefix='/api')
PAID = ('preorder', 'delivered', 'refunded')


def _mine(db: DB, user: User, device_id: int):
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == user.id)).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    return d


# ---------- a Mac's name and load ----------

class DeviceIn(BaseModel):
    name: str = ''


@router.patch('/devices/{device_id}')
def rename(device_id: int, body: DeviceIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """The customer's own name for a rental ("构建机"), shown instead of the model. Empty clears it."""
    ratelimit.hit('rename:user:%d' % user.id, 60, 3600)
    d = _mine(db, user, device_id)
    name = re.sub(r'[\x00-\x1f\x7f<>]', '', body.name or '').strip()[:40]
    d.name = name or None
    db.commit()
    return device_json(d)


RANGES = {'24h': (24, 600), '7d': (168, 3600)}       # hours shown, seconds per point


def series(db: DB, machine_id, since, step):
    """[[unix seconds, cpu %, memory %, disk %, rx B/s, tx B/s], ...] averaged per step (disk: the highest)."""
    epoch = func.extract('epoch', MachineMetric.at)
    bucket = (func.floor(epoch / step) * step).label('b')
    rows = db.execute(select(bucket, func.avg(MachineMetric.cpu), func.avg(MachineMetric.mem), func.max(MachineMetric.disk),
                             func.avg(MachineMetric.rx), func.avg(MachineMetric.tx))
                      .where(MachineMetric.machine_id == machine_id, MachineMetric.at >= since).group_by(bucket).order_by(bucket)).all()
    r1 = lambda v: None if v is None else round(float(v), 1)
    ri = lambda v: None if v is None else int(v)
    return [[int(b), r1(c), r1(m), r1(d), ri(rx), ri(tx)] for b, c, m, d, rx, tx in rows]


@router.get('/devices/{device_id}/metrics')
def device_metrics(device_id: int, range: str = '24h', user: User = Depends(require_user), db: DB = Depends(get_db)):
    """The load of the customer's Mac since their rental began (never anything from an earlier tenant)."""
    ratelimit.hit('metrics:user:%d' % user.id, 240, 600)
    d = _mine(db, user, device_id)
    hours, step = RANGES.get(range, RANGES['24h'])
    out = {'range': range if range in RANGES else '24h', 'step': step, 'points': [], 'live': live_of(d)}
    if d.status != 'active' or not d.machine_id:
        return out
    t = now()
    since = max(t - timedelta(hours=hours), d.starts_at or t - timedelta(hours=hours))
    out['since'] = iso(since)
    out['points'] = series(db, d.machine_id, since, step)
    return out


# ---------- the overview page ----------

def _price_month(db: DB, d: Device, user: User):
    """What one more month of this rental costs the customer now (with their own discount), or None."""
    from .shop import SpecIn, priced
    ai = {a['provider']: {'tier': a.get('tier'), 'guard': a.get('guard')} for a in d.ai or [] if a.get('tier')}
    try:
        q, _, _ = priced(db, SpecIn(model=d.model, chip=d.chip, cpu=d.cpu, gpu=d.gpu, memory_gb=d.memory_gb, storage_gb=d.storage_gb,
                                    months=1, ai=ai), user, kind='renew')
        return q['total']
    except Exception:
        return None


def _spend(db: DB, user: User, since, until=None):
    net = Order.total - func.coalesce(Order.refund_amount, 0)
    stmt = select(func.coalesce(func.sum(net), 0)).where(Order.user_id == user.id, Order.status.in_(PAID), Order.paid_at >= since)
    cnet = CardOrder.total - func.coalesce(CardOrder.refund_amount, 0)
    cards = select(func.coalesce(func.sum(cnet), 0)).where(CardOrder.user_id == user.id, CardOrder.status.in_(PAID), CardOrder.paid_at >= since)
    if until:
        stmt = stmt.where(Order.paid_at < until)
        cards = cards.where(CardOrder.paid_at < until)
    return int(db.execute(stmt).scalar_one()) + int(db.execute(cards).scalar_one())     # Macs and cards together


def activity(db: DB, user: User, limit=8):
    """Recent things that happened to the account, newest first. The page words them in the customer's language."""
    ev = []
    for o in db.execute(select(Order).where(Order.user_id == user.id, Order.status.in_(PAID)).order_by(Order.paid_at.desc()).limit(limit)).scalars():
        ev.append((o.paid_at, {'type': 'renewed' if o.kind == 'renew' else 'ordered', 'no': o.no, 'model': o.model, 'chip': o.chip,
                               'amount': o.total, 'pay': o.pay_method}))
    for c in db.execute(select(CardOrder).where(CardOrder.user_id == user.id, CardOrder.status.in_(PAID)).order_by(CardOrder.paid_at.desc()).limit(limit)).scalars():
        ev.append((c.paid_at, {'type': 'card', 'no': c.no, 'product': c.product_name if user.lang == 'zh-CN' else c.product_name_en,
                               'label': optlabel.label(c.sku_label, c.sku_label_en, user.lang), 'qty': c.qty, 'amount': c.total, 'pay': c.pay_method, 'status': c.status}))
    for tp in db.execute(select(TopUp).where(TopUp.user_id == user.id, TopUp.status == 'paid').order_by(TopUp.paid_at.desc()).limit(limit)).scalars():
        ev.append((tp.paid_at, {'type': 'topup', 'amount': tp.amount, 'pay': tp.pay_method}))
    for c in db.execute(select(Compensation).where(Compensation.user_id == user.id, Compensation.revoked_at.is_(None))
                        .order_by(Compensation.id.desc()).limit(limit)).scalars():
        ev.append((c.created_at, {'type': 'compensated', 'hours': c.hours, 'minutes': c.minutes, 'device': c.device_id}))
    ids = [d for (d,) in db.execute(select(Device.id).where(Device.user_id == user.id)).all()]
    if ids:
        jobs = db.execute(select(MachineJob, Device.id).join(Device, Device.machine_id == MachineJob.machine_id)
                          .where(Device.id.in_(ids), MachineJob.reason == 'customer', MachineJob.actor_id == user.id,
                                 MachineJob.status.in_(('done', 'failed')))
                          .order_by(MachineJob.id.desc()).limit(limit)).all()
        for j, did in jobs:
            ev.append((j.done_at or j.created_at, {'type': 'job', 'kind': j.kind, 'ok': j.status == 'done', 'device': did}))
    for t in db.execute(select(Ticket).where(Ticket.user_id == user.id).order_by(Ticket.updated_at.desc()).limit(limit)).scalars():
        staff = [m for m in t.messages if m.staff]
        if staff:
            ev.append((staff[-1].created_at, {'type': 'reply', 'no': t.no, 'unread': unread(t)}))
    ev = [e for e in ev if e[0]]
    ev.sort(key=lambda e: e[0], reverse=True)
    return [dict(e[1], at=iso(e[0])) for e in ev[:limit]]


@router.get('/overview')
def overview(user: User = Depends(require_user), db: DB = Depends(get_db)):
    t = now()
    rows = db.execute(select(Device).where(Device.user_id == user.id, Device.status.in_(('active', 'pending', 'expired')))
                      .order_by(Device.ends_at.is_(None), Device.ends_at)).scalars().all()
    devices = []
    for d in rows:
        j = {'id': d.id, 'status': d.status, 'nickname': d.name, 'model': d.model, 'chip': d.chip, 'cpu': d.cpu, 'gpu': d.gpu,
             'memory_gb': d.memory_gb, 'storage_gb': d.storage_gb, 'starts_at': iso(d.starts_at), 'ends_at': iso(d.ends_at),
             'auto_renew': bool(d.auto_renew), 'live': live_of(d), 'spark': []}
        if d.status == 'active' and d.machine_id:
            since = max(t - timedelta(hours=24), d.starts_at or t)
            j['spark'] = [[p[0], p[1]] for p in series(db, d.machine_id, since, 1800)]
        devices.append(j)
    month0 = revenue.month_start()
    soon = [d for d in rows if d.status == 'active' and d.auto_renew and d.ends_at and d.ends_at < t + timedelta(days=30)]
    renew = [{'device': d.id, 'at': iso(d.ends_at), 'amount': _price_month(db, d, user)} for d in soon]
    w = wallet_json(db, user)
    unpaid = db.execute(select(func.count()).select_from(Order).where(Order.user_id == user.id, Order.status == 'unpaid', guest.shown(Order))).scalar_one()
    tickets = db.execute(select(Ticket).where(Ticket.user_id == user.id, Ticket.status != 'closed')).scalars().all()
    return {'devices': devices,
            'spend': {'month': _spend(db, user, month0), 'last_month': _spend(db, user, revenue.month_start(back=1), month0)},
            'wallet': {'balance': w['balance'], 'available': w['available'], 'debt': w['debt'], 'overdue': w['overdue']},
            'renew30': {'total': sum(r['amount'] or 0 for r in renew), 'items': renew},
            'unpaid_orders': unpaid, 'unread_tickets': sum(1 for x in tickets if unread(x)),
            'unread_no': next((x.no for x in sorted(tickets, key=lambda x: x.updated_at, reverse=True) if unread(x)), None),
            'activity': activity(db, user)}


@router.get('/spend')
def monthly_spend(user: User = Depends(require_user), db: DB = Depends(get_db)):
    """What the customer paid per month over the last 12 months (orders, net of refunds), oldest first."""
    out = []
    for i in range(11, -1, -1):
        a, b = revenue.month_start(back=i), revenue.month_start(back=i - 1) if i else None
        out.append({'month': '%04d-%02d' % (a.year, a.month), 'amount': _spend(db, user, a, b)})
    return {'months': out}


@router.get('/wallet/history')
def balance_history(user: User = Depends(require_user), db: DB = Depends(get_db)):
    """The balance after each change over the last 90 days, oldest first, plus the balance before them."""
    since = now() - timedelta(days=90)
    rows = db.execute(select(BalanceTxn).where(BalanceTxn.user_id == user.id, BalanceTxn.created_at >= since).order_by(BalanceTxn.id)).scalars().all()
    before = db.execute(select(BalanceTxn.balance_after).where(BalanceTxn.user_id == user.id, BalanceTxn.created_at < since)
                        .order_by(BalanceTxn.id.desc()).limit(1)).scalar_one_or_none()
    return {'since': iso(since), 'start': before if before is not None else (rows[0].balance_after - rows[0].amount if rows else user.balance),
            'points': [[iso(x.created_at), x.balance_after] for x in rows], 'balance': user.balance}


# ---------- two-step sign-in ----------

def _qr(uri):
    svg = segno.make(uri, error='m').svg_inline(scale=5, dark='#1d1d1f', border=2)
    return 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode()


@router.get('/me/2fa')
def twostep_state(user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Whether two-step sign-in is on; when it is off, a fresh secret to scan (kept until it is switched on)."""
    u = db.merge(user)
    if u.role == 'admin':
        raise HTTPException(403, 'admin_account')
    if u.totp_enabled:
        return {'enabled': True, 'recovery_left': twostep.recovery_left(u)}
    if not u.totp_secret:
        u.totp_secret = seal(totp.new_secret())
        db.commit()
    secret = unseal(u.totp_secret)
    uri = totp.uri(secret, u.email)
    return {'enabled': False, 'secret': ' '.join(secret[i:i + 4] for i in range(0, len(secret), 4)), 'uri': uri, 'qr': _qr(uri)}


class EnableIn(BaseModel):
    code: str
    password: str


@router.post('/me/2fa/enable')
def twostep_enable(body: EnableIn, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('2fa:user:%d' % user.id, 10, 900)
    u = db.merge(user)
    if u.role == 'admin':
        raise HTTPException(403, 'admin_account')
    if u.totp_enabled:
        raise HTTPException(409, 'already_on')
    if not check_password(u.password_hash, (body.password or '')[:256]):
        raise HTTPException(400, 'bad_password')
    step = totp.verify(unseal(u.totp_secret) if u.totp_secret else '', body.code, u.totp_last)
    if step is None:
        raise HTTPException(400, 'bad_otp')
    codes, stored = twostep.new_recovery_codes()
    u.totp_last, u.totp_enabled, u.recovery_codes = step, True, stored
    keep = getattr(request.state, 'session_id', None)
    db.query(Session).filter(Session.user_id == u.id, Session.kind == 'user', Session.id != keep).delete()   # other sign-ins had no second step
    db.add(AuditLog(actor_id=u.id, action='user_2fa_on', target=u.email, detail=client_ip(request)))
    mailer.send_totp(db, u, client_ip(request), on=True)
    db.commit()
    mailer.kick()
    return {'enabled': True, 'recovery_codes': codes}


class DisableIn(BaseModel):
    password: str
    code: str


@router.post('/me/2fa/disable')
def twostep_disable(body: DisableIn, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('2fa:user:%d' % user.id, 10, 900)
    u = db.merge(user)
    if not u.totp_enabled or u.role == 'admin':
        raise HTTPException(409, 'already_off')
    if not check_password(u.password_hash, (body.password or '')[:256]):
        raise HTTPException(400, 'bad_password')
    if not twostep.check(u, body.code):
        raise HTTPException(400, 'bad_otp')
    u.totp_enabled, u.totp_secret, u.recovery_codes = False, None, None
    db.add(AuditLog(actor_id=u.id, action='user_2fa_off', target=u.email, detail=client_ip(request)))
    mailer.send_totp(db, u, client_ip(request), on=False)
    db.commit()
    mailer.kick()
    return {'enabled': False}


@router.post('/me/2fa/recovery')
def twostep_new_codes(body: DisableIn, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Ten new recovery codes; the old ones stop working."""
    ratelimit.hit('2fa:user:%d' % user.id, 10, 900)
    u = db.merge(user)
    if not u.totp_enabled or u.role == 'admin':
        raise HTTPException(409, 'already_off')
    if not check_password(u.password_hash, (body.password or '')[:256]):
        raise HTTPException(400, 'bad_password')
    if not twostep.check(u, body.code):
        raise HTTPException(400, 'bad_otp')
    codes, stored = twostep.new_recovery_codes()
    u.recovery_codes = stored
    db.add(AuditLog(actor_id=u.id, action='user_2fa_codes', target=u.email, detail=client_ip(request)))
    db.commit()
    return {'recovery_codes': codes}


# ---------- where the account is signed in ----------

def agent_name(ua):
    """'Chrome · macOS' from a user-agent string (brand names only, nothing to translate)."""
    ua = ua or ''
    browser = ('Edge' if 'Edg/' in ua else 'Opera' if 'OPR/' in ua else 'Firefox' if 'Firefox/' in ua else
               'Chrome' if 'Chrome/' in ua or 'CriOS/' in ua else 'Safari' if 'Safari/' in ua else '')
    system = ('iPhone' if 'iPhone' in ua else 'iPad' if 'iPad' in ua else 'Android' if 'Android' in ua else 'macOS' if 'Mac OS X' in ua
              else 'Windows' if 'Windows' in ua else 'Linux' if 'Linux' in ua else '')
    return ' · '.join(x for x in (browser, system) if x) or (ua[:40] if ua else '')


def _sid(s):
    return s.id[:16]


@router.get('/me/sessions')
def my_sessions(request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Session).where(Session.user_id == user.id, Session.kind == 'user', Session.expires_at > now())
                      .order_by(Session.last_seen_at.desc().nulls_last(), Session.created_at.desc())).scalars().all()
    cur = getattr(request.state, 'session_id', None)
    return {'sessions': [{'id': _sid(s), 'current': s.id == cur, 'ip': s.ip, 'agent': agent_name(s.user_agent),
                          'created_at': iso(s.created_at), 'last_seen_at': iso(s.last_seen_at or s.created_at)} for s in rows]}


@router.post('/me/sessions/{sid}/revoke')
def revoke_session(sid: str, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    if not re.fullmatch(r'[0-9a-f]{16}', sid or ''):
        raise HTTPException(404, 'not_found')
    cur = getattr(request.state, 'session_id', None)
    n = db.query(Session).filter(Session.user_id == user.id, Session.kind == 'user', Session.id.startswith(sid), Session.id != cur) \
        .delete(synchronize_session=False)
    if not n:
        raise HTTPException(404, 'not_found')
    db.commit()
    return {'ok': True}


@router.post('/me/sessions/revoke-others')
def revoke_others(request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    cur = getattr(request.state, 'session_id', None)
    n = db.query(Session).filter(Session.user_id == user.id, Session.kind == 'user', Session.id != cur).delete(synchronize_session=False)
    db.commit()
    return {'ok': True, 'signed_out': n}
