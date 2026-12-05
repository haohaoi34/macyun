"""Data for the operations screen (/admin/screen and the overview page), the to-do queue and the global search.

Everything here only reads. The screen asks again every 5 seconds, so each scene is built at most once per CACHE_SECONDS
however many screens are open. Customer e-mail addresses are always masked; a wall screen can also drop every amount.
Times are Beijing time, money is US cents unless the key says otherwise."""
import re
import threading
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session as DB

from . import fleet, health, revenue, stock, store
from .config import settings
from .models import (ApiApplication, AuditLog, CardOrder, Device, HostingRequest, Machine, MachineJob, MachineMetric, Order, OutMail, TgMessage, Ticket,
                     TopUp, User, now, spec_key)

CST = timezone(timedelta(hours=8))
CACHE_SECONDS = 5
_cache, _lock = {}, threading.Lock()
SCENES = ('overview', 'fleet', 'business')
LEVELS = {'critical': 0, 'serious': 1, 'warning': 2, 'info': 3}
JOB_NAMES = {'refresh': '刷新状态', 'diagnose': '诊断', 'reboot': '重启', 'shutdown': '关机', 'setup': '初始化', 'remote': '远程工具',
             'lock': '锁定', 'unlock': '解锁', 'wipe': '抹掉', 'update': '更新代理', 'reset': '重置客户环境'}
REASONS = {'manual': '管理员操作', 'batch': '批量操作', 'expired': '到期自动', 'renewed': '续费自动', 'register': '登记自动',
           'customer': '客户自助', 'assign': '分配自动'}
PAY = {'alipay': '支付宝', 'usdt': 'USDT', 'balance': '余额', 'manual': '后台分配', 'wxpay': '微信'}


def mask(email):
    """u***@example.com: enough to tell customers apart on a screen others can see."""
    if not email or '@' not in email:
        return ''
    a, b = email.split('@', 1)
    return a[:1] + '***@' + b


def cst(t):
    return t.astimezone(CST) if t else None


def ago(t, at=None):
    """'12 分钟' / '6 小时' / '3 天'."""
    s = max(0, int(((at or now()) - t).total_seconds())) if t else 0
    return '%d 分钟' % (s // 60) if s < 5400 else '%d 小时' % (s // 3600) if s < 172800 else '%d 天' % (s // 86400)


# ---------- the machine room ----------

def rows_of(machines):
    """Group machines into rack rows for the drawing. Labels such as PNH-A01 … PNH-A10 give row A; labels that do not
    group (serial numbers) fall back to one row per model, cut into rows of 12."""
    keys = {}
    for m in machines:
        k = re.sub(r'[\s_-]*\d+$', '', m.label or '') or '?'
        keys.setdefault(k, []).append(m)
    if 1 <= len(keys) <= 12 and len(keys) <= max(1, len(machines) // 2):
        out = []
        for k in sorted(keys):
            name = re.split(r'[\s_-]', k)[-1] or k
            out.append({'name': name[-6:], 'machines': sorted(keys[k], key=lambda m: m.label)})
        return out
    out = []
    for model in sorted({m.model for m in machines}):
        ms = sorted([m for m in machines if m.model == model], key=lambda m: m.label)
        for i in range(0, len(ms), 12):
            out.append({'name': model.replace('Mac ', '') + (' %d' % (i // 12 + 1) if len(ms) > 12 else ''), 'machines': ms[i:i + 12]})
    return out


def state_of(m, on):
    if m.status == 'rented':
        return 'rent' if on else 'down'
    if m.status == 'available':
        return ('spare' if m.spare else 'free') if (on or not m.agent_token) else 'idle'
    return 'work'


def machines(db: DB):
    """Every Mac as the rack drawing needs it."""
    t = now()
    off = fleet.offline_minutes(db)
    devs = {d.machine_id: d for d in db.execute(select(Device).where(Device.status == 'active')).scalars()}
    ms = db.execute(select(Machine).order_by(Machine.label)).scalars().all()
    rows = []
    for r in rows_of(ms):
        items = []
        for m in r['machines']:
            on = fleet.online(m, off) if m.agent_token else None
            mt = m.metrics or {}
            d = devs.get(m.id)
            num = lambda k: round(float(mt[k]), 1) if on and isinstance(mt.get(k), (int, float)) else None
            short = re.sub(r'^.*?(\d+)$', r'\1', m.label) if re.search(r'\d+$', m.label or '') else (m.label or '')[-6:]
            items.append({'id': m.id, 'label': m.label, 'short': (r['name'] + short) if r['name'] and len(r['name']) <= 2 else short,
                          'model': m.model, 'chip': m.chip, 'mem': m.memory_gb, 'status': m.status, 'state': state_of(m, on),
                          'online': on, 'cpu': num('cpu'), 'memp': num('mem'), 'disk': round(float(mt['disk']), 1) if isinstance(mt.get('disk'), (int, float)) else None,
                          'seen': int((t - m.agent_seen_at).total_seconds() // 60) if m.agent_seen_at else None,
                          'user': mask(d.user.email) if d else None,
                          'ends': round((d.ends_at - t).total_seconds() / 86400, 1) if d and d.ends_at else None})
        rows.append({'name': r['name'], 'machines': items})
    return rows


def _flat(rows):
    return [m for r in rows for m in r['machines']]


# ---------- what needs doing ----------

def todo(db: DB, mask_emails=True):
    """Everything that needs a person, most urgent first: [{'lv', 'kind', 'text', 'meta', 'href', 'at'}]."""
    t = now()
    out = []
    em = mask if mask_emails else (lambda e: e)
    add = lambda lv, kind, text, meta='', href='', at=None: out.append({'lv': lv, 'kind': kind, 'text': text, 'meta': meta, 'href': href,
                                                                     'at': at.isoformat() if at else None, '_t': at})
    off = fleet.offline_minutes(db)
    for m in db.execute(select(Machine).where(Machine.status == 'rented', Machine.agent_token.is_not(None))).scalars():
        if not fleet.online(m, off):
            d = db.execute(select(Device).where(Device.machine_id == m.id, Device.status == 'active')).scalars().first()
            add('critical', 'offline', '出租中的 %s 离线' % m.label, '已 %s%s' % (ago(m.agent_seen_at, t) if m.agent_seen_at else '很久',
                                                                       '，客户 ' + em(d.user.email) if d else ''), '/admin/machines/%d' % m.id, m.agent_seen_at)
    if not store.epay_ready(db) and not store.epusdt_ready(db):
        add('critical', 'payments', '支付宝和 USDT 都没有配置', '客户现在只能用余额付款', '/admin/settings')
    for o in db.execute(select(Order).where(Order.status == 'preorder').order_by(Order.deadline_at)).scalars():
        left = (o.deadline_at - t).total_seconds() / 3600 if o.deadline_at else 99
        lv = 'critical' if left <= 0 else 'serious' if left < 24 else 'warning'
        add(lv, 'preorder', '预定订单等待开通' if left > 0 else '预定订单已超时', '%s %s %dGB，%s' % (
            o.model, o.chip, o.memory_gb, '剩 %d 小时' % left if left > 0 else '超时 %d 小时' % -left), '/admin/orders/' + o.no, o.paid_at)
    # Card pre-orders: one line per face value (an import serves them all at once), as urgent as its oldest order.
    waiting = db.execute(select(CardOrder.sku_id, func.count(), func.coalesce(func.sum(CardOrder.qty), 0), func.min(CardOrder.deadline_at),
                                func.min(CardOrder.paid_at), func.min(CardOrder.product_name), func.min(CardOrder.sku_label))
                         .where(CardOrder.status == 'preorder').group_by(CardOrder.sku_id)).all()
    for sku_id, n, need, deadline, paid_at, name, label in waiting:
        left = (deadline - t).total_seconds() / 3600 if deadline else 99
        lv = 'critical' if left <= 0 else 'serious' if left < 24 else 'warning'
        add(lv, 'cards', '点卡预定等待发货' if left > 0 else '点卡预定已超时', '%s %s，%d 单共 %d 张，%s' % (
            name, label, n, need, '最早一单剩 %d 小时' % left if left > 0 else '最早一单超时 %d 小时' % -left), '/admin/cards/stock?sku=%d' % sku_id, paid_at)
    b = health.backup_state(db)
    if b.get('problem') and not settings.dev_mode:
        add('serious', 'backup', '数据库备份有问题', b['problem'][:60], '/admin/ops', b.get('at'))
    n = db.execute(select(func.count()).select_from(MachineJob).where(MachineJob.status == 'failed', MachineJob.created_at > t - timedelta(hours=24))).scalar_one()
    if n:
        add('serious', 'jobs', '%d 个机器任务失败' % n, '过去 24 小时', '/admin/fleet?f=alert')
    locked = db.execute(select(Machine).where(Machine.activation_lock.is_(True))).scalars().all()
    if locked:
        add('serious', 'alock', '%d 台机器开着激活锁' % len(locked), '、'.join(m.label for m in locked[:4]), '/admin/fleet?f=alert')
    n = db.execute(select(func.count()).select_from(OutMail).where(OutMail.status == 'failed')).scalar_one()
    if n:
        add('serious', 'mail', '%d 封邮件发送失败' % n, '客户可能没收到通知', '/admin/mail')
    n = db.execute(select(func.count()).select_from(TgMessage).where(TgMessage.status == 'failed')).scalar_one()
    if n:
        add('warning', 'tg', '%d 条 Telegram 通知发送失败' % n, '', '/admin/notify')
    ai = [d for d in db.execute(select(Device).where(Device.status.in_(('active', 'pending')))).scalars() if any(a.get('status') != 'active' for a in d.ai or [])]
    if ai:
        add('warning', 'ai', '%d 台设备的 AI 订阅待开通' % len(ai), '、'.join('#%d' % d.id for d in ai[:5]), '/admin/todo#ai')
    soon = db.execute(select(Device).where(Device.status == 'active', Device.auto_renew.is_(False), Device.ends_at < t + timedelta(days=3))
                      .order_by(Device.ends_at)).scalars().all()
    if soon:
        add('warning', 'expiring', '%d 台设备 3 天内到期，没开自动续费' % len(soon), '、'.join((d.machine.label if d.machine else '#%d' % d.id) for d in soon[:4]),
            '/admin/todo#expiring')
    open_t = db.execute(select(Ticket).where(Ticket.status == 'open').order_by(Ticket.updated_at)).scalars().all()
    if open_t:
        add('warning', 'tickets', '%d 张工单待回复' % len(open_t), '最早一张已等 %s' % ago(open_t[0].updated_at, t), '/admin/tickets', open_t[0].updated_at)
    n = db.execute(select(func.count()).select_from(User).where(User.balance < 0, User.debt_since < t - timedelta(days=7))).scalar_one()
    if n:
        add('warning', 'debt', '%d 个客户欠费超过 7 天' % n, '', '/admin/billing')
    for r in stock.forecast(db)['rows']:
        if r['buy'] > 0:
            p = r['spec'].split('|')
            add('warning', 'stock', '%s %s %sGB 需要补货 %d 台' % (p[0], p[1], p[4], r['buy']),
                '现货 %d 台，近 30 天卖出 %d 台' % (r['stock'], r['sold30']), '/admin/stock')
    n = db.execute(select(func.count()).select_from(HostingRequest).where(HostingRequest.status == 'new')).scalar_one()
    if n:
        add('info', 'hosting', '%d 个新的托管申请' % n, '等待报价', '/admin/hosting?status=new')
    n = db.execute(select(func.count()).select_from(ApiApplication).where(ApiApplication.status == 'pending')).scalar_one()
    if n:
        add('info', 'api', '%d 个 API 申请待审核' % n, '', '/admin/api')
    out.sort(key=lambda x: (LEVELS[x['lv']], x['_t'] or t))
    for x in out:
        x.pop('_t')
    return out


def lights(db: DB):
    """The system check along the top of the screen: [{'name', 'ok', 'note'}]."""
    from . import monitor
    day = now() - timedelta(hours=24)
    worker = not settings.run_tasks or time.monotonic() - monitor._state['started'] < 300 or time.monotonic() - monitor._state['worker_at'] < 300
    mail_failed = db.execute(select(func.count()).select_from(OutMail).where(OutMail.status == 'failed', OutMail.created_at > day)).scalar_one()
    tg_failed = db.execute(select(func.count()).select_from(TgMessage).where(TgMessage.status == 'failed', TgMessage.created_at > day)).scalar_one()
    b = health.backup_state(db)
    return [{'name': '数据库', 'ok': True},
            {'name': '后台任务', 'ok': worker, 'note': '' if worker else '超过 5 分钟没运行'},
            {'name': '支付宝', 'ok': store.epay_ready(db), 'note': '' if store.epay_ready(db) else '未配置'},
            {'name': 'USDT', 'ok': store.epusdt_ready(db), 'note': '' if store.epusdt_ready(db) else '未配置'},
            {'name': '邮件', 'ok': bool(settings.smtp_host) and not mail_failed, 'note': '未配置' if not settings.smtp_host else ('%d 封失败' % mail_failed if mail_failed else '')},
            {'name': 'Telegram', 'ok': bool(store.get(db, 'tg_token')) and not tg_failed,
             'note': '未配置' if not store.get(db, 'tg_token') else ('%d 条失败' % tg_failed if tg_failed else '')},
            {'name': '异地备份', 'ok': bool(b.get('ok')) or settings.dev_mode, 'note': '' if b.get('ok') else ('开发环境' if settings.dev_mode else '有问题')}]


# ---------- money ----------

def daily(db: DB, days=30):
    day = func.date_trunc('day', func.timezone('Asia/Shanghai', Order.paid_at))
    since = datetime.now(CST).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)
    rows = db.execute(revenue._paid(select(day, func.coalesce(func.sum(revenue._net()), 0), func.count()), since).group_by(day)).all()
    got = {r[0].date(): (int(r[1]), r[2]) for r in rows}
    sold = revenue.cards_by(db, 'day', since)        # card sales count like any other money received
    out = []
    for i in range(days):
        d = (since + timedelta(days=i)).date()
        out.append({'d': d.strftime('%m-%d'), 'usd': got.get(d, (0, 0))[0] + sold.get(d, (0, 0))[0], 'n': got.get(d, (0, 0))[1] + sold.get(d, (0, 0))[1]})
    return out


def renewal_trend(db: DB, months=6):
    """Share of rentals that were renewed, per Beijing-time month: renewals paid ÷ (renewals + rentals that ended)."""
    out = []
    for i in range(months - 1, -1, -1):
        a, b = revenue.month_start(back=i), revenue.month_start(back=i - 1) if i else now()
        renewed = db.execute(select(func.count()).select_from(Order).where(Order.kind == 'renew', Order.status.in_(revenue.PAID),
                                                                           Order.paid_at >= a, Order.paid_at < b)).scalar_one()
        ended = db.execute(select(func.count()).select_from(Device).where(Device.status.in_(('expired', 'released')),
                                                                          Device.ends_at >= a, Device.ends_at < b)).scalar_one()
        out.append({'label': '%d月' % a.month, 'rate': round(renewed * 100 / (renewed + ended)) if renewed + ended else None,
                    'renewed': renewed, 'ended': ended})
    return out


def kpis(db: DB, rows):
    tot = revenue.totals(db)
    mrr, _ = revenue.mrr(db)
    flat = _flat(rows)
    d = daily(db, 8)
    agents = [m for m in flat if m['online'] is not None]
    rate = stock.renewal_rate(db)
    return {'today': tot['today']['total'], 'today_orders': tot['today']['orders'], 'avg7': sum(x['usd'] for x in d[:-1]) // 7,
            'month_cards': tot['month']['cards'], 'month': tot['month']['total'], 'last_month': tot['last_month']['total'], 'year': tot['year']['total'], 'all': tot['all']['total'],
            'mrr': mrr['total'], 'mrr_devices': mrr['devices'], 'machines': len(flat), 'rented': sum(1 for m in flat if m['status'] == 'rented'),
            'online': sum(1 for m in agents if m['online']), 'agents': len(agents), 'rented_offline': sum(1 for m in flat if m['state'] == 'down'),
            'free': sum(1 for m in flat if m['state'] == 'free'), 'renewal_rate': round(rate * 100) if rate is not None else None}


# ---------- scenes ----------

def _load(db: DB, hours=24, step=1800):
    """CPU of the rented machines: average and busiest, per step."""
    epoch = func.extract('epoch', MachineMetric.at)
    b = (func.floor(epoch / step) * step).label('b')
    rows = db.execute(select(b, func.avg(MachineMetric.cpu), func.max(MachineMetric.cpu)).join(Machine, Machine.id == MachineMetric.machine_id)
                      .where(Machine.status == 'rented', MachineMetric.at > now() - timedelta(hours=hours)).group_by(b).order_by(b)).all()
    return [{'t': datetime.fromtimestamp(int(r[0]), CST).strftime('%H:%M'), 'avg': round(float(r[1] or 0), 1), 'max': round(float(r[2] or 0), 1)} for r in rows]


def _events(db: DB, limit=12):
    ev = []
    for o in db.execute(select(Order).where(Order.status.in_(revenue.PAID)).order_by(Order.paid_at.desc()).limit(limit)).scalars():
        ev.append((o.paid_at, 'pay', '%s %s %s %dGB' % ('续费' if o.kind == 'renew' else '新订单', o.model, o.chip, o.memory_gb),
                   '$%s %s' % ('{:,.0f}'.format(o.total / 100), PAY.get(o.pay_method, o.pay_method)), '/admin/orders/' + o.no))
    for c in db.execute(select(CardOrder).where(CardOrder.status.in_(revenue.PAID)).order_by(CardOrder.paid_at.desc()).limit(limit)).scalars():
        ev.append((c.paid_at, 'pay', '点卡 %s %s × %d' % (c.product_name, c.sku_label, c.qty),
                   '$%s %s' % ('{:,.2f}'.format(c.total / 100), PAY.get(c.pay_method, c.pay_method)), '/admin/cards/orders/' + c.no))
    for tp in db.execute(select(TopUp).where(TopUp.status == 'paid').order_by(TopUp.paid_at.desc()).limit(4)).scalars():
        ev.append((tp.paid_at, 'pay', '充值到账', '$%s %s' % ('{:,.0f}'.format(tp.amount / 100), PAY.get(tp.pay_method, tp.pay_method)), '/admin/billing'))
    for j in db.execute(select(MachineJob).where(MachineJob.status.in_(('done', 'failed'))).order_by(MachineJob.id.desc()).limit(limit)).scalars():
        ev.append((j.done_at or j.created_at, 'fail' if j.status == 'failed' else 'job',
                   '%s %s%s' % (j.machine.label, JOB_NAMES.get(j.kind, j.kind), '失败' if j.status == 'failed' else '完成'),
                   REASONS.get(j.reason or '', ''), '/admin/machines/%d/agent' % j.machine_id))
    for tk in db.execute(select(Ticket).order_by(Ticket.created_at.desc()).limit(4)).scalars():
        ev.append((tk.created_at, 'ticket', '新工单 ' + tk.no, '', '/admin/tickets/' + tk.no))
    ev = [e for e in ev if e[0]]
    ev.sort(key=lambda e: e[0], reverse=True)
    return [{'t': cst(e[0]).strftime('%H:%M') if e[0] > now() - timedelta(hours=20) else cst(e[0]).strftime('%m-%d'),
             'kind': e[1], 'text': e[2], 'meta': e[3], 'href': e[4]} for e in ev[:limit]]


def _expiring(db: DB, days=30):
    today = datetime.now(CST).date()
    got = defaultdict(lambda: [0, 0])
    for d in db.execute(select(Device).where(Device.status == 'active', Device.ends_at < now() + timedelta(days=days))).scalars():
        k = (cst(d.ends_at).date() - today).days
        if 0 <= k < days:
            got[k][1 if d.auto_renew else 0] += 1
    return [{'d': (today + timedelta(days=i)).strftime('%m-%d'), 'manual': got[i][0], 'auto': got[i][1]} for i in range(days)]


def _stock(db: DB):
    out = []
    for r in stock.forecast(db)['rows']:
        p = r['spec'].split('|')
        out.append({'name': '%s %s' % (p[0], p[1]), 'mem': int(p[4]), 'stock': r['stock'], 'rented': r['rented'], 'days': r['days_left'],
                    'buy': r['buy'], 'sold30': r['sold30']})
    return out[:6]


def overview(db: DB):
    rows = machines(db)
    return {'rows': rows, 'kpi': kpis(db, rows), 'daily': daily(db),
            'monthly': [{'label': m['label'], 'rent': m['rent'], 'ai': m['ai'], 'cards': m['cards'], 'orders': m['orders']} for m in revenue.monthly(db)],
            'load': _load(db), 'events': _events(db), 'expiring': _expiring(db), 'stock': _stock(db)}


def fleet_scene(db: DB):
    rows = machines(db)
    flat = _flat(rows)
    rented = [m for m in flat if m['status'] == 'rented']
    hour = func.date_trunc('hour', MachineMetric.at)
    since = now() - timedelta(hours=24)
    heat = db.execute(select(MachineMetric.machine_id, hour, func.avg(MachineMetric.cpu)).where(MachineMetric.at > since,
                      MachineMetric.machine_id.in_([m['id'] for m in rented] or [0])).group_by(MachineMetric.machine_id, hour)).all()
    h0 = now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=23)
    hours = [cst(h0 + timedelta(hours=i)).strftime('%H') for i in range(24)]
    cells = []
    idx = {m['id']: i for i, m in enumerate(rented)}
    for mid, h, v in heat:
        x = int((h - h0).total_seconds() // 3600)
        if 0 <= x < 24 and mid in idx and v is not None:
            cells.append([x, idx[mid], round(float(v))])
    jobs = db.execute(select(MachineJob).where(or_(MachineJob.status.in_(('queued', 'sent')),
                                                   (MachineJob.status == 'failed') & (MachineJob.created_at > now() - timedelta(hours=24))))
                      .order_by(MachineJob.id.desc()).limit(14)).scalars().all()
    by_spec = defaultdict(lambda: defaultdict(int))
    for m in flat:
        by_spec['%s %s %dGB' % (m['model'], m['chip'], m['mem'])][m['state']] += 1
    k = kpis(db, rows)
    cpus = [m['cpu'] for m in rented if m['cpu'] is not None]
    k.update(avg_cpu=round(sum(cpus) / len(cpus)) if cpus else None, hot=sum(1 for c in cpus if c >= 80),
             disk_full=sum(1 for m in flat if (m['disk'] or 0) >= 85))
    return {'rows': rows, 'kpi': k, 'heat': {'hours': hours, 'machines': [m['label'] for m in rented], 'cells': cells},
            'jobs': [{'t': cst(j.created_at).strftime('%H:%M'), 'machine': j.machine.label, 'kind': JOB_NAMES.get(j.kind, j.kind), 'status': j.status,
                      'reason': REASONS.get(j.reason or '', ''), 'message': (j.message or '')[:40], 'href': '/admin/machines/%d/agent' % j.machine_id} for j in jobs],
            'specs': [{'name': n, **dict(v)} for n, v in sorted(by_spec.items())],
            'load': _load(db)}


def business(db: DB):
    rows = machines(db)
    k = kpis(db, rows)
    months = revenue.monthly(db)
    rate = store.rate(db)
    from .admin.fleet_views import cost_usd
    by = revenue.by_spec(db)
    payback = []
    for (model, chip), r in sorted(by.items(), key=lambda x: -x[1]['total']):
        cost = db.execute(select(func.coalesce(func.sum(Machine.cost_cny), 0), func.count()).where(Machine.model == model, Machine.chip == chip,
                                                                                                    Machine.cost_cny.is_not(None))).one()
        cusd = cost_usd(int(cost[0]), rate) if cost[0] else 0
        payback.append({'name': '%s %s' % (model, chip), 'total': r['total'], 'rent': r['rent'], 'cost': cusd, 'machines': cost[1],
                        'pct': round(r['rent'] * 100 / cusd) if cusd else None})
    mth_col = func.date_trunc('month', func.timezone('Asia/Shanghai', Order.paid_at))
    kind = db.execute(revenue._paid(select(mth_col, Order.kind, func.coalesce(func.sum(revenue._net()), 0)), revenue.month_start(back=11))
                      .group_by(mth_col, Order.kind)).all()
    nk = defaultdict(lambda: {'new': 0, 'renew': 0})
    for mth, kd, v in kind:
        nk[(mth.year, mth.month)][kd if kd in ('new', 'renew') else 'new'] += int(v)
    since = now() - timedelta(days=90)
    pays = db.execute(revenue._paid(select(Order.pay_method, func.coalesce(func.sum(revenue._net()), 0)), since).group_by(Order.pay_method)).all()
    tops = db.execute(select(TopUp.pay_method, func.coalesce(func.sum(TopUp.amount), 0)).where(TopUp.status == 'paid', TopUp.paid_at >= since)
                      .group_by(TopUp.pay_method)).all()
    sold = db.execute(revenue._cards_paid(select(CardOrder.pay_method, func.coalesce(func.sum(revenue._card_net()), 0)), since)
                      .group_by(CardOrder.pay_method)).all()
    pm = defaultdict(int)
    for p, v in list(pays) + list(tops) + list(sold):
        pm[p] += int(v)
    cost_all = sum(x['cost'] for x in payback)
    k['payback'] = round(sum(x['rent'] for x in payback if x['cost']) * 100 / cost_all) if cost_all else None
    return {'rows': [], 'kpi': k, 'monthly': [{'label': m['label'], 'rent': m['rent'], 'ai': m['ai'], 'cards': m['cards'], 'orders': m['orders'],
                                               'new': nk[(m['year'], m['month'])]['new'], 'renew': nk[(m['year'], m['month'])]['renew']} for m in months],
            'payback': payback, 'renewal': renewal_trend(db), 'pay': [{'name': PAY.get(p, p), 'amount': v} for p, v in sorted(pm.items(), key=lambda x: -x[1])],
            'daily': daily(db)}


BUILD = {'overview': overview, 'fleet': fleet_scene, 'business': business}
FLEET_TODO = ('offline', 'jobs', 'alock', 'stock', 'expiring', 'preorder')
MONEY_KEYS = {'today', 'month', 'month_cards', 'last_month', 'year', 'all', 'mrr', 'avg7', 'usd', 'rent', 'ai', 'cards', 'total', 'amount', 'new', 'renew', 'cost'}


def _strip_money(x):
    """The same data with every amount removed (wall screens in a room customers walk through)."""
    if isinstance(x, dict):
        return {k: (None if k in MONEY_KEYS and isinstance(v, (int, float)) else _strip_money(v)) for k, v in x.items()}
    if isinstance(x, list):
        return [_strip_money(v) for v in x]
    return x


def screen(db: DB, scene='overview', money=True):
    """One scene of the operations screen, built at most once per CACHE_SECONDS."""
    scene = scene if scene in SCENES else 'overview'
    key = (scene, bool(money))
    with _lock:
        hit = _cache.get(key)
        if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
            return hit[1]
    data = BUILD[scene](db)
    data['health'] = lights(db)
    td = todo(db)
    data['verdict'] = {'critical': sum(1 for x in td if x['lv'] == 'critical'), 'todo': len(td)}
    data['todo'] = [x for x in td if x['kind'] in FLEET_TODO][:5] if scene == 'fleet' else td[:9]
    data['scene'] = scene
    data['at'] = datetime.now(CST).strftime('%Y-%m-%d %H:%M:%S')
    data['money'] = bool(money)
    if not money:
        data = _strip_money(data)
    with _lock:
        _cache[key] = (time.monotonic(), data)
    return data


def todo_counts(db: DB):
    """(critical, total) of the to-do queue for the bell in the back-office header, cached like the scenes."""
    with _lock:
        hit = _cache.get('todo')
        if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
            return hit[1]
    td = todo(db)
    out = {'critical': sum(1 for x in td if x['lv'] == 'critical'), 'total': len(td)}
    with _lock:
        _cache['todo'] = (time.monotonic(), out)
    return out


def forget():
    with _lock:
        _cache.clear()


# ---------- global search ----------

def search(db: DB, q):
    """Orders, customers, machines, tickets and devices matching what an admin typed: [{'kind', 'title', 'meta', 'href'}]."""
    q = (q or '').strip()[:120]
    if len(q) < 2:
        return []
    like = '%' + q.replace('%', '').replace('_', '\\_') + '%'
    out = []
    for o in db.execute(select(Order).where(or_(Order.no.ilike(like), Order.trade_no.ilike(like), Order.reference.ilike(like)))
                        .order_by(Order.id.desc()).limit(8)).scalars():
        out.append({'kind': '订单', 'title': o.no, 'meta': '%s %s · %s · %s' % (o.model, o.chip, o.user.email, o.status), 'href': '/admin/orders/' + o.no})
    for c in db.execute(select(CardOrder).where(or_(CardOrder.no.ilike(like), CardOrder.trade_no.ilike(like))).order_by(CardOrder.id.desc()).limit(8)).scalars():
        out.append({'kind': '点卡订单', 'title': c.no, 'meta': '%s %s × %d · %s · %s' % (c.product_name, c.sku_label, c.qty, c.user.email, c.status),
                    'href': '/admin/cards/orders/' + c.no})
    for tp in db.execute(select(TopUp).where(TopUp.no.ilike(like)).limit(4)).scalars():
        out.append({'kind': '充值', 'title': tp.no, 'meta': tp.user.email, 'href': '/admin/users/%d' % tp.user_id})
    for u in db.execute(select(User).where(or_(User.email.ilike(like), User.contact.ilike(like), User.bill_company.ilike(like)))
                        .order_by(User.id.desc()).limit(8)).scalars():
        out.append({'kind': '客户', 'title': u.email, 'meta': ' · '.join(x for x in (u.contact, u.bill_company) if x), 'href': '/admin/users/%d' % u.id})
    for m in db.execute(select(Machine).where(or_(Machine.label.ilike(like), Machine.serial.ilike(like), Machine.ip.ilike(like), Machine.agent_ip.ilike(like),
                                                  Machine.lan_ip.ilike(like), Machine.hostname.ilike(like))).order_by(Machine.label).limit(8)).scalars():
        out.append({'kind': '机器', 'title': m.label, 'meta': '%s %s · %s · %s' % (m.model, m.chip, m.ip or m.agent_ip or '', m.status), 'href': '/admin/machines/%d' % m.id})
    for t in db.execute(select(Ticket).where(Ticket.no.ilike(like)).limit(4)).scalars():
        out.append({'kind': '工单', 'title': t.no, 'meta': t.user.email, 'href': '/admin/tickets/' + t.no})
    if q.lstrip('#').isdigit():
        d = db.get(Device, int(q.lstrip('#')))
        if d:
            out.append({'kind': '设备', 'title': '#%d %s %s' % (d.id, d.model, d.chip), 'meta': d.user.email, 'href': '/admin/devices/%d' % d.id})
    return out


# ---------- detail-page timelines ----------

def _ev(at, kind, text, meta='', href=''):
    return {'at': at, 'kind': kind, 'text': text, 'meta': meta, 'href': href}


def _audit(db: DB, target):
    from .admin.views import ACTIONS
    return [_ev(a.created_at, 'audit', ACTIONS.get(a.action, a.action), ' · '.join(x for x in ((a.actor.email if a.actor else '系统'), (a.detail or '')[:80]) if x))
            for a in db.execute(select(AuditLog).where(AuditLog.target == target).order_by(AuditLog.id.desc()).limit(40)).scalars()]


def order_timeline(db: DB, o: Order, *, financial: bool, audit: bool):
    ev = [_ev(o.created_at, 'start', '下单', '%s · %s' % (o.user.email, PAY.get(o.pay_method, o.pay_method)))]
    if financial and o.paid_at:
        ev.append(_ev(o.paid_at, 'pay', '付款到账', '$%s' % '{:,.2f}'.format(o.total / 100)))
    if o.delivered_at:
        ev.append(_ev(o.delivered_at, 'ok', '已开通' if o.kind == 'new' else '续费生效', (o.device.machine.label if o.device and o.device.machine else '')))
    if financial and o.refund_amount:
        ev.append(_ev(o.paid_at, 'warn', '已退款', '$%s · %s' % ('{:,.2f}'.format(o.refund_amount / 100), o.refund_ref or '')))
    if audit:
        ev += _audit(db, o.no)
    return sorted([e for e in ev if e['at']], key=lambda e: e['at'], reverse=True)


def device_timeline(db: DB, d: Device, *, financial: bool, audit: bool):
    from .models import Compensation
    ev = []
    for o in db.execute(select(Order).where(Order.device_id == d.id, Order.status.in_(revenue.PAID + ('refunded',))).order_by(Order.paid_at)).scalars():
        detail = '%s · %d 个月' % (o.no, o.months)
        if financial:
            detail += ' · $%s' % '{:,.2f}'.format(o.total / 100)
        ev.append(_ev(o.paid_at, 'pay', '新租' if o.kind == 'new' else '续费', detail, '/admin/orders/' + o.no))
    for c in db.execute(select(Compensation).where(Compensation.device_id == d.id)).scalars():
        ev.append(_ev(c.created_at, 'warn' if not c.revoked_at else 'muted', '补偿 %d 小时%s' % (c.hours, '（已撤销）' if c.revoked_at else ''),
                      '离线 %d 分钟' % c.minutes if c.kind == 'outage' else (c.note or '手动')))
    if d.machine_id and d.starts_at:
        for j in db.execute(select(MachineJob).where(MachineJob.machine_id == d.machine_id, MachineJob.created_at >= d.starts_at)
                            .order_by(MachineJob.id.desc()).limit(30)).scalars():
            ev.append(_ev(j.done_at or j.created_at, 'fail' if j.status == 'failed' else 'job', '%s%s' % (JOB_NAMES.get(j.kind, j.kind),
                          {'failed': '失败', 'done': '完成', 'queued': '排队中', 'sent': '执行中', 'cancelled': '已取消'}.get(j.status, '')),
                          REASONS.get(j.reason or '', '')))
    if audit:
        ev += _audit(db, 'device:%d' % d.id)
    return sorted([e for e in ev if e['at']], key=lambda e: e['at'], reverse=True)[:60]


def user_timeline(db: DB, u: User, *, financial: bool, audit: bool):
    if u.status == 'guest':
        ev = [_ev(u.created_at, 'start', '免注册购买（还没有注册）', u.lang)]
    elif u.claimed_at:
        ev = [_ev(u.created_at, 'start', '免注册购买', u.lang), _ev(u.claimed_at, 'ok', '注册', '之前免注册买的订单已归入账户')]
    else:
        ev = [_ev(u.created_at, 'start', '注册', u.lang)]
    if u.last_login_at:
        ev.append(_ev(u.last_login_at, 'muted', '最近登录网站', ''))
    if financial:
        for o in db.execute(select(Order).where(Order.user_id == u.id, Order.paid_at.is_not(None)).order_by(Order.paid_at.desc()).limit(20)).scalars():
            ev.append(_ev(o.paid_at, 'pay', ('续费' if o.kind == 'renew' else '下单') + ' ' + o.no, '$%s · %s' % ('{:,.2f}'.format(o.total / 100), PAY.get(o.pay_method, o.pay_method)),
                          '/admin/orders/' + o.no))
        for c in db.execute(select(CardOrder).where(CardOrder.user_id == u.id, CardOrder.paid_at.is_not(None)).order_by(CardOrder.paid_at.desc()).limit(20)).scalars():
            detail = '%s %s × %d · $%s · %s' % (c.product_name, c.sku_label, c.qty, '{:,.2f}'.format(c.total / 100), PAY.get(c.pay_method, c.pay_method))
            ev.append(_ev(c.paid_at, 'pay', '点卡 ' + c.no, detail, '/admin/cards/orders/' + c.no))
        for tp in db.execute(select(TopUp).where(TopUp.user_id == u.id, TopUp.status == 'paid').order_by(TopUp.paid_at.desc()).limit(10)).scalars():
            ev.append(_ev(tp.paid_at, 'pay', '充值 ' + tp.no, '$%s · %s' % ('{:,.2f}'.format(tp.amount / 100), PAY.get(tp.pay_method, tp.pay_method))))
    for t in db.execute(select(Ticket).where(Ticket.user_id == u.id).order_by(Ticket.id.desc()).limit(10)).scalars():
        ev.append(_ev(t.created_at, 'ticket', '工单 ' + t.no, t.status, '/admin/tickets/' + t.no))
    if audit:
        ev += _audit(db, u.email)
    return sorted([e for e in ev if e['at']], key=lambda e: e['at'], reverse=True)[:60]
