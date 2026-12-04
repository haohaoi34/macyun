"""Back office: fleet monitoring (机群监控), agent settings (代理设置), jobs for one or many Macs, and the
monitoring / revenue part of a machine's page. Registered on the same /admin router as views.py."""
import re
import secrets
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from fastapi import Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DB

from .. import notify, charts, fleet, revenue, store
from ..config import settings
from ..db import get_db
from ..models import Device, Machine, MachineJob, MachineMetric, Order, User, now
from ..security import check_csrf
from .views import CST, admin, alarm, audit, back, deny, form, render, require_area, router, step_up, templates, verified


# ---------- template helpers ----------

def _ago(d):
    if not d:
        return '从未'
    s = int((now() - d).total_seconds())
    if s < 60:
        return '刚刚'
    if s < 3600:
        return '%d 分钟前' % (s // 60)
    if s < 86400:
        return '%d 小时前' % (s // 3600)
    return '%d 天前' % (s // 86400)


def _uptime(sec):
    sec = charts._value(sec)
    if sec is None:
        return '—'
    d, rest = divmod(int(sec), 86400)
    h, rest = divmod(rest, 3600)
    return '%d 天 %d 小时' % (d, h) if d else '%d 小时 %d 分' % (h, rest // 60)


def _pct(v):
    v = charts._value(v)
    return '—' if v is None else '%.0f%%' % v


templates.env.filters.update(ago=_ago, uptime=_uptime, rate=charts.rate, nbytes=charts.nbytes, meter=charts.meter, pctf=_pct)
templates.env.globals.update(JOB_KINDS=fleet.JOB_KINDS, JOB_STATUS=fleet.JOB_STATUS, REASONS=fleet.REASONS)

BATCH = ('refresh', 'reboot', 'rotate', 'lock', 'unlock', 'remote', 'probe', 'update', 'setup', 'shutdown')
SAFE_JOBS = ('refresh', 'probe')     # everything else changes a Mac, so it needs the authenticator code


def _usd_txt(cents):
    return 'US${:,.0f}'.format((cents or 0) / 100)


def cost_usd(fen, rate):
    """A purchase cost entered in yuan (fen), in US cents at today's rate: revenue is in US dollars."""
    return int(fen * 100 / (Decimal(str(rate)) * 100)) if fen and rate else 0


def renters(db):
    """{machine_id: Device} for rentals that still hold their machine (active or expired, not yet released)."""
    rows = db.execute(select(Device).where(Device.status.in_(('active', 'expired')), Device.machine_id.is_not(None))
                      .order_by(Device.id)).scalars().all()
    return {d.machine_id: d for d in rows}


def months_between(a, b):
    return max((b - a).total_seconds() / (30.44 * 86400), 0) if a and b else 0


def machine_alerts(m, dev, off_minutes, version, last_job):
    """What needs attention on this machine, in words: [(level, text)]."""
    out = []
    if m.agent_token:
        if not fleet.online(m, off_minutes):
            out.append(('bad', '离线（%s联系）' % ('最后 ' + _ago(m.agent_seen_at) if m.agent_seen_at else '从未')))
        if m.activation_lock:
            out.append(('bad', '激活锁已开启'))
        disk = (m.metrics or {}).get('disk')
        if disk is not None and disk >= 90:
            out.append(('bad' if disk >= 95 else 'warn', '磁盘 %.0f%%' % disk))
        if dev and dev.status == 'active' and m.access == 'locked':
            out.append(('bad', '客户在租，远程却已锁定'))
        if dev and dev.status == 'expired' and m.access == 'open':
            out.append(('warn', '已到期，远程未锁定'))
        if m.status == 'available' and m.access == 'locked':
            out.append(('warn', '空闲但远程已锁定，不会交付'))
        sha = (m.tools or {}).get('sha')
        if m.agent_version and m.agent_version != version:
            out.append(('warn', '代理版本 %s，最新 %s' % (m.agent_version, version)))
        elif sha and sha != fleet.agent_script()[2]:
            out.append(('warn', '代理有更新，等待自动安装'))
        if last_job and last_job.status == 'failed':
            out.append(('warn', '上一个任务「%s」失败' % fleet.JOB_KINDS.get(last_job.kind, last_job.kind)))
        if m.status == 'setup':
            out.append(('warn', '初始化中'))
    return out


# ---------- 机群监控 ----------

@router.get('/fleet', response_class=HTMLResponse)
def fleet_page(request: Request, f: str = 'all', q: str = '', sort: str = 'label', page: int = 1,
               db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'fleet')
    t = now()
    off = fleet.offline_minutes(db)
    _, version, _ = fleet.agent_script()
    machines = db.execute(select(Machine).order_by(Machine.model, Machine.chip, Machine.label, Machine.id)).scalars().all()
    rent = renters(db)
    rate = store.rate(db)
    rev_all, rev_month = revenue.per_machine(db), revenue.per_machine(db, since=revenue.month_start())
    mrr, mrr_dev = revenue.mrr(db)
    pending = dict(db.execute(select(MachineJob.machine_id, func.count()).where(MachineJob.status.in_(('queued', 'sent')))
                              .group_by(MachineJob.machine_id)).all())
    last_jobs = {}
    for j in db.execute(select(MachineJob).where(MachineJob.id.in_(
            select(func.max(MachineJob.id)).group_by(MachineJob.machine_id)))).scalars():
        last_jobs[j.machine_id] = j
    deliverable_ids = {i for (i,) in db.execute(select(Machine.id).where(fleet.deliverable(db)))}

    rows = []
    for m in machines:
        dev = rent.get(m.id)
        ra, rm = rev_all.get(m.id, {}), rev_month.get(m.id, {})
        since = m.purchased_at or m.created_at
        months = months_between(since, t)
        r = {'m': m, 'dev': dev, 'online': fleet.online(m, off) if m.agent_token else None,
             'total': ra.get('total', 0), 'rent': ra.get('rent', 0), 'month': rm.get('total', 0), 'orders': ra.get('orders', 0),
             'mrr': mrr_dev.get(dev.id) if dev and dev.status == 'active' else None,
             'payback': (ra.get('rent', 0) * 100.0 / cost_usd(m.cost_cny, rate)) if m.cost_cny else None,
             'per_month': ra.get('rent', 0) / months if months >= 1 else None, 'months': months,
             'pending': pending.get(m.id, 0), 'deliverable': m.id in deliverable_ids,
             'alerts': machine_alerts(m, dev, off, version, last_jobs.get(m.id))}
        rows.append(r)

    counts = {'all': len(rows), 'online': sum(1 for r in rows if r['online']), 'offline': sum(1 for r in rows if r['online'] is False),
              'noagent': sum(1 for r in rows if r['online'] is None), 'alert': sum(1 for r in rows if r['alerts'])}
    for st in ('rented', 'available', 'setup', 'recycle', 'maintenance'):
        counts[st] = sum(1 for r in rows if r['m'].status == st)
    counts['deliverable'] = len(deliverable_ids)

    shown = rows
    if f in ('rented', 'available', 'setup', 'recycle', 'maintenance'):
        shown = [r for r in rows if r['m'].status == f]
    elif f == 'online':
        shown = [r for r in rows if r['online']]
    elif f == 'offline':
        shown = [r for r in rows if r['online'] is False]
    elif f == 'noagent':
        shown = [r for r in rows if r['online'] is None]
    elif f == 'alert':
        shown = [r for r in rows if r['alerts']]
    q = q.strip()
    if q:
        ql = q.lower()
        shown = [r for r in shown if any(ql in (v or '').lower() for v in (
            r['m'].label, r['m'].serial, r['m'].hostname, r['m'].ip, r['m'].lan_ip, r['m'].chip,
            r['dev'].user.email if r['dev'] else None))]
    keys = {'revenue': lambda r: -r['total'], 'month': lambda r: -r['month'], 'cpu': lambda r: -((r['m'].metrics or {}).get('cpu') or -1),
            'seen': lambda r: (r['m'].agent_seen_at or datetime(1970, 1, 1, tzinfo=CST)), 'payback': lambda r: -(r['payback'] or -1),
            'ends': lambda r: (r['dev'].ends_at if r['dev'] and r['dev'].ends_at else datetime(2999, 1, 1, tzinfo=CST))}
    if sort in keys:
        shown = sorted(shown, key=keys[sort])

    totals = revenue.totals(db)
    months = revenue.monthly(db, 12)
    cost = sum(r['m'].cost_cny or 0 for r in rows)
    cost_usd_all = sum(cost_usd(r['m'].cost_cny, rate) for r in rows)
    cost_rent = sum(r['rent'] for r in rows if r['m'].cost_cny)
    spec_rev = revenue.by_spec(db)
    specs = {}
    for r in rows:
        k = (r['m'].model, r['m'].chip)
        s = specs.setdefault(k, {'model': k[0], 'chip': k[1], 'n': 0, 'rented': 0, 'cost': 0, 'cost_usd': 0})
        s['n'] += 1
        s['rented'] += r['m'].status == 'rented'
        s['cost'] += r['m'].cost_cny or 0
        s['cost_usd'] += cost_usd(r['m'].cost_cny, rate)
    for k, v in spec_rev.items():
        s = specs.setdefault(k, {'model': k[0], 'chip': k[1], 'n': 0, 'rented': 0, 'cost': 0, 'cost_usd': 0})
        s.update(v)
    spec_rows = sorted(specs.values(), key=lambda s: -s.get('total', 0))
    failed_24h = db.execute(select(func.count()).select_from(MachineJob)
                            .where(MachineJob.status == 'failed', MachineJob.done_at > t - timedelta(hours=24))).scalar_one()
    rented_offline = [r for r in rows if r['online'] is False and r['m'].status == 'rented']
    locked_alerts = [r for r in rows if r['m'].activation_lock]
    total = len(shown)
    pages = max(1, -(-total // 100))
    page = max(1, min(page, pages))
    return render(request, 'fleet.html', nav='fleet', rows=shown[(page - 1) * 100:page * 100], counts=counts,
                  page=page, pages=pages, total=total, f=f, q=q, sort=sort, totals=totals,
                  months=months, chart=charts.bar_chart(months, _usd_txt), mrr=mrr, cost=cost, cost_usd=cost_usd_all, cost_rent=cost_rent,
                  spec_rows=spec_rows, failed_24h=failed_24h, rented_offline=rented_offline, locked_alerts=locked_alerts,
                  off=off, version=version, batch=BATCH, has_key=bool(fleet.enroll_key(db)))


@router.post('/fleet/batch')
async def fleet_batch(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    raw = await request.form()
    check_csrf(request, raw.get('csrf', ''))
    bad = deny(me, 'fleet')
    if bad:
        return back('/admin/fleet', err=bad)
    action = raw.get('action') or ''
    ids = [int(x) for x in raw.getlist('id') if str(x).isdigit()][:1000]
    url = raw.get('back') if (raw.get('back') or '').startswith('/admin/fleet') else '/admin/fleet'
    if action not in BATCH:
        return back(url, err='请选择要执行的操作')
    if not ids:
        return back(url, err='请先勾选机器')
    if action not in SAFE_JOBS:
        bad = step_up(request, raw, me)
        if bad:
            return back(url, err=bad)
    done = skipped = 0
    for m in db.execute(select(Machine).where(Machine.id.in_(ids))).scalars():
        j = fleet.enqueue(db, m, action, 'batch', me.id)
        if j:
            done += 1
        else:
            skipped += 1
    audit(db, request, 'machine_job', 'batch', '%s × %d' % (action, done))
    if action not in SAFE_JOBS and done > 1:
        alarm(db, request, '<b>批量机器操作：%s × %d 台</b>' % (notify.e(fleet.JOB_KINDS[action]), done))
    db.commit()
    msg = '已为 %d 台机器排队「%s」' % (done, fleet.JOB_KINDS[action]) + ('，%d 台没有安装代理已跳过' % skipped if skipped else '')
    return back(url, ok=msg)


# ---------- one machine ----------

def machine_context(db: DB, m: Machine, rng: str = '24h'):
    """Monitoring, jobs and revenue for the machine page (views.machine_form)."""
    t = now()
    hours = {'6h': 6, '24h': 24, '7d': 168}.get(rng, 24)
    start = t - timedelta(hours=hours)
    rows = db.execute(select(MachineMetric).where(MachineMetric.machine_id == m.id, MachineMetric.at >= start)
                      .order_by(MachineMetric.at)).scalars().all()
    if hours > 24:                       # 10-minute averages keep the chart light
        buckets = {}
        for r in rows:
            key = int(r.at.timestamp()) // 600
            buckets.setdefault(key, []).append(r)
        pts = []
        for key in sorted(buckets):
            b = buckets[key]
            avg = lambda attr: (sum(getattr(x, attr) for x in b if getattr(x, attr) is not None) /
                                max(1, sum(1 for x in b if getattr(x, attr) is not None))) if any(getattr(x, attr) is not None for x in b) else None
            pts.append((b[len(b) // 2].at, avg('cpu'), avg('mem'), avg('gpu'), avg('disk'), avg('rx'), avg('tx')))
        gap = 1500
    else:
        pts = [(r.at, r.cpu, r.mem, r.gpu, r.disk, r.rx, r.tx) for r in rows]
        gap = 240
    col = lambda i: [(p[0], p[i]) for p in pts]
    usage = charts.line_chart([('CPU', '#0071e3', col(1)), ('内存', '#b25000', col(2)), ('GPU', '#1f8a3b', col(3))],
                              start, t, ymax=100, gap_seconds=gap, label='CPU、内存、GPU 使用率', width=900)
    net = charts.line_chart([('下行', '#0071e3', col(5)), ('上行', '#b25000', col(6))], start, t, fmt=charts.rate,
                            gap_seconds=gap, label='网络速度', width=900)
    disk = charts.line_chart([('磁盘', '#6e6e73', col(4))], start, t, ymax=100, gap_seconds=gap, label='磁盘使用率', height=110, width=900)
    jobs = db.execute(select(MachineJob).where(MachineJob.machine_id == m.id).order_by(MachineJob.id.desc()).limit(30)).scalars().all()
    machine_col = func.coalesce(Order.machine_id, Device.machine_id)
    orders = db.execute(select(Order).outerjoin(Device, Order.device_id == Device.id)
                        .where(machine_col == m.id, Order.status.in_(revenue.PAID + ('refunded',)))
                        .order_by(Order.paid_at.desc()).limit(60)).scalars().all()
    ra = revenue.per_machine(db).get(m.id, {})
    rm = revenue.per_machine(db, since=revenue.month_start()).get(m.id, {})
    since = m.purchased_at or m.created_at
    months = months_between(since, t)
    _, version, _ = fleet.agent_script()
    return {'range': rng if rng in ('6h', '24h', '7d') else '24h', 'usage_chart': usage, 'net_chart': net, 'disk_chart': disk,
            'jobs': jobs, 'm_orders': orders, 'rev': {'total': ra.get('total', 0), 'rent': ra.get('rent', 0), 'orders': ra.get('orders', 0),
                                                       'month': rm.get('total', 0), 'months': months,
                                                       'per_month': ra.get('rent', 0) / months if months >= 1 else None,
                                                       'payback': ra.get('rent', 0) * 100.0 / cost_usd(m.cost_cny, store.rate(db)) if m.cost_cny else None},
            'online': fleet.online(m, fleet.offline_minutes(db)), 'version': version, 'samples': len(rows),
            'dev_fleet': settings.dev_mode}


@router.post('/machines/{mid:int}/job')
async def machine_job(mid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    bad = deny(me, 'fleet')
    if bad:
        return back(request.url.path.replace('/job', '').replace('/agent', ''), err=bad)
    m = db.get(Machine, mid)
    url = '/admin/machines/%d#agent' % mid
    if not m:
        return back('/admin/machines', err='机器不存在')
    kind = f.get('kind')
    if kind not in fleet.JOB_KINDS:
        return back(url, err='未知操作')
    if not m.agent_token:
        return back(url, err='这台机器还没有安装代理')
    if kind not in SAFE_JOBS:
        bad = step_up(request, f, me)
        if bad:
            return back(url, err=bad)
    j = fleet.enqueue(db, m, kind, 'manual', me.id)
    audit(db, request, 'machine_job', 'machine:%d' % m.id, kind)
    db.commit()
    return back(url, ok='已排队「%s」，代理会在下一次联系时执行（约 %d 秒内）' % (fleet.JOB_KINDS[kind], fleet.interval(db)) if j else '无法排队')


@router.post('/machines/{mid:int}/agent')
async def machine_agent(mid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    bad = deny(me, 'fleet')
    if bad:
        return back(request.url.path.replace('/job', '').replace('/agent', ''), err=bad)
    m = db.get(Machine, mid)
    if not m:
        return back('/admin/machines', err='机器不存在')
    url = '/admin/machines/%d#agent' % mid
    act = f.get('action')
    if act == 'unbind':
        bad = step_up(request, f, me)
        if bad:
            return back(url, err=bad)
        m.agent_token = None
        alarm(db, request, '<b>解除代理绑定</b>\n机器：%s' % notify.e(m.label))
        fleet.cancel_pending(db, m, '已解除代理绑定')
        audit(db, request, 'machine_unbind', 'machine:%d' % m.id, m.label)
        msg = '已解除绑定。这台 Mac 上的代理会被拒绝，需要重新运行安装命令才能再接入'
    elif act == 'cancel':
        j = db.execute(select(MachineJob).where(MachineJob.id == int(f.get('job') or 0), MachineJob.machine_id == m.id)).scalar_one_or_none()
        if not j or j.status not in ('queued', 'sent'):
            return back(url, err='这个任务已经结束')
        j.status, j.done_at, j.message = 'cancelled', now(), '由 %s 取消' % me.email
        audit(db, request, 'job_cancel', 'machine:%d' % m.id, j.kind)
        msg = '已取消任务'
    elif act == 'clear_alerts':
        m.alerts = {}
        msg = '已清除告警记录，问题仍在的话会重新提醒'
    else:
        return back(url, err='未知操作')
    db.commit()
    return back(url, ok=msg)


# ---------- 代理设置 ----------

TENANT_RE = re.compile(r'^[a-z_][a-z0-9_]{0,30}$')
RESERVED = {'root', 'daemon', 'nobody', 'admin', 'wheel', 'guest', 'macyun'}


@router.get('/fleet/settings', response_class=HTMLResponse)
def fleet_settings(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'owner')
    v = {k: store.get(db, k) for k in store.DEFAULTS if k.startswith('agent_') and k not in store.SECRET}
    pkgs = []
    for key, label in (('agent_pkg_uu', 'UU 远程'), ('agent_pkg_sunlogin', '向日葵')):
        url, sha, problem = fleet.resolve_package(v[key])
        pkgs.append({'label': label, 'source': v[key], 'url': url, 'sha': sha, 'problem': problem})
    for line in (v['agent_pkg_extra'] or '').splitlines():
        if line.strip():
            url, sha, problem = fleet.resolve_package(line)
            pkgs.append({'label': '其他', 'source': line.strip(), 'url': url, 'sha': sha, 'problem': problem})
    _, version, sha = fleet.agent_script()
    key = fleet.enroll_key(db) if settings.dev_mode or verified(request) else ''
    return render(request, 'fleet_settings.html', nav='fleet_settings', v=v, cmd=key, dev_fleet=settings.dev_mode,
                  key_until=fleet.enroll_key_until(db), key_hours=fleet.KEY_HOURS,
                  pkgs=pkgs, files=fleet.package_files(), pkg_dir=settings.agent_packages_dir, version=version, sha=sha,
                  site=settings.site_url, https=settings.site_url.startswith('https://'), retention=settings.retention_days)


@router.post('/fleet/settings')
async def fleet_settings_save(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    bad = deny(me, 'owner')
    if bad:
        return back(request.url.path.replace('/job', '').replace('/agent', ''), err=bad)
    url = '/admin/fleet/settings'
    act = f.get('action')
    if act == 'expire_key':
        store.put(db, 'agent_enroll_key_until', '')
        audit(db, request, 'fleet_key', None, '作废密钥')
        db.commit()
        return back(url, ok='安装命令已作废')
    bad = step_up(request, f, me)          # a new key lets a Mac in; the settings decide what is installed as root
    if bad:
        return back(url, err=bad)
    if act in ('new_key', 'rotate_key'):
        hours = int(f.get('key_hours') or 24) if (f.get('key_hours') or '').isdigit() else 24
        hours = hours if hours in fleet.KEY_HOURS else 24
        try:
            fleet.new_enroll_key(db, hours, f.get('enroll_serial') or '')
        except ValueError:
            return back(url, err='请输入已核验的 Mac 序列号')
        if not settings.dev_mode:
            hours = 1
        audit(db, request, 'fleet_key', None, '新密钥，%d 小时有效' % hours)
        alarm(db, request, '<b>生成了新的 Mac 安装命令</b>（%d 小时有效）' % hours)
        db.commit()
        return back(url, ok='已生成新的安装命令，%d 小时内有效。已经接入的机器不受影响，旧的安装命令从现在起失效' % hours)
    tenant = (f.get('agent_tenant_user') or '').strip()
    if not TENANT_RE.match(tenant) or tenant in RESERVED:
        return back(url, err='客户账户名只能用小写字母、数字和下划线，以字母开头，并且不能是 root、admin 等系统保留名')
    try:
        iv = int(f.get('agent_interval') or 30)
        om = int(f.get('agent_offline_minutes') or 5)
        if not 10 <= iv <= 300 or not 1 <= om <= 1440 or om * 60 < iv * 2:
            raise ValueError
    except ValueError:
        return back(url, err='心跳间隔填 10–300 秒；离线判定填 1–1440 分钟，并且至少是心跳间隔的两倍')
    for k in ('agent_uu_app', 'agent_uu_cli', 'agent_sunlogin_app'):
        p = (f.get(k) or '').strip()
        if p and (not p.startswith('/') or '\n' in p or len(p) > 300):
            return back(url, err='软件路径需要以 / 开头，例如 /Applications/网易UU远程.app')
    for k in ('agent_pkg_uu', 'agent_pkg_sunlogin'):
        src = (f.get(k) or '').strip()
        if src:
            _, _, problem = fleet.resolve_package(src)
            if problem:
                return back(url, err='%s：%s' % (src, problem))
    extra = '\n'.join(line.strip() for line in (f.get('agent_pkg_extra') or '').splitlines() if line.strip())
    for line in extra.splitlines():
        _, _, problem = fleet.resolve_package(line)
        if problem:
            return back(url, err='%s：%s' % (line, problem))
    store.put(db, 'agent_tenant_user', tenant)
    for k in ('agent_tenant_admin', 'agent_auto_list', 'agent_auto_update'):
        store.put(db, k, '1' if f.get(k) else '0')
    store.put(db, 'agent_interval', str(iv))
    store.put(db, 'agent_offline_minutes', str(om))
    for k in ('agent_pkg_uu', 'agent_pkg_sunlogin', 'agent_uu_app', 'agent_uu_cli', 'agent_sunlogin_app'):
        store.put(db, k, f.get(k) or '')
    store.put(db, 'agent_pkg_extra', extra)
    audit(db, request, 'fleet_settings', None, 'tenant=%s admin=%s interval=%d' % (tenant, f.get('agent_tenant_admin') and 1 or 0, iv))
    alarm(db, request, '<b>修改了代理设置</b>（预装软件、客户账户权限等）')
    db.commit()
    return back(url, ok='代理设置已保存')


def parse_money(s):
    """'12,999.50' (yuan) -> fen, '' -> None."""
    s = (s or '').replace(',', '').replace('¥', '').strip()
    if not s:
        return None
    try:
        v = Decimal(s)
    except InvalidOperation:
        raise ValueError('bad_money')
    if v < 0 or v > 10_000_000:
        raise ValueError('bad_money')
    return int((v * 100).to_integral_value())
