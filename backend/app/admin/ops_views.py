"""Back office: 运营设置 (bot check, outage compensation, receipts, stock warnings, monitoring and log shipping), 价格
(the price editor), 库存预测 and spare machines, 报表导出 (CSV), Webhook, receipts, and compensation on a rental.
Registered on the same /admin router as views.py."""
import copy
import csv
import io
import json
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from fastapi import Depends, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from .. import monitor, pricing, receipts, revenue, sla, stock, store, webhooks
from ..db import get_db
from ..models import (AuditLog, BalanceTxn, CardOrder, Compensation, Device, FinancialApproval, Invoice, Machine, Order, TopUp, User, Webhook,
                      WebhookDelivery, now)
from .views import CST, PAY_METHOD, _dt, _speclabel, _usd, admin, alarm, audit, back, deny, form, render, require_area, router, step_up


# ---------- 运营设置 ----------

OPS_KEYS = ('turnstile_on', 'turnstile_site_key', 'sla_on', 'sla_min_minutes', 'sla_factor', 'sla_cap_hours', 'invoice_company',
            'invoice_address', 'invoice_tax_id', 'invoice_email', 'invoice_note', 'stock_alert_days', 'log_ship_on', 'log_ship_url')


@router.get('/ops', response_class=HTMLResponse)
def ops_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    v = {k: store.get(db, k) for k in OPS_KEYS}
    return render(request, 'ops.html', nav='ops', v=v, has_ts_secret=bool(store.get(db, 'turnstile_secret')),
                  has_heartbeat=bool(store.get(db, 'heartbeat_url')), has_ship_token=bool(store.get(db, 'log_ship_token')),
                  mon=monitor.status(db))


def _https(url):
    return not url or (url.startswith('https://') and len(url) <= 500 and ' ' not in url)


@router.post('/ops')
async def ops_save(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    bad = deny(me, 'owner')
    if bad:
        return back('/admin/ops', err=bad)
    f = await form(request)
    bad = step_up(request, f, me)
    if bad:
        return back('/admin/ops', err=bad)
    act = f.get('action') or 'save'
    if act == 'test_heartbeat':
        monitor._state['ping_at'] = 0.0
        ok = monitor.ping(db)
        return back('/admin/ops', ok='已发送心跳') if ok else back('/admin/ops', err='心跳没有发出去：没有填地址，或者那个地址连不上（详情见服务器日志）')
    if act == 'test_logs':
        import logging
        logging.getLogger('macyun.security').warning('test line from the back office (%s)', me.email)
        monitor._conf['at'] = 0.0
        n = monitor.ship_once()
        return back('/admin/ops', ok='已发送 %d 条日志' % n) if n else back('/admin/ops', err='日志没有发出去：请确认已开启、地址和令牌正确')
    ints = {'sla_min_minutes': (5, 1440), 'sla_cap_hours': (1, 2160), 'stock_alert_days': (1, 90)}
    vals = {}
    for k, (lo, hi) in ints.items():
        try:
            n = int(f.get(k) or '')
            assert lo <= n <= hi
            vals[k] = str(n)
        except (ValueError, AssertionError):
            return back('/admin/ops', err='数字超出范围：%s 要在 %d 到 %d 之间' % ({'sla_min_minutes': '最短离线分钟', 'sla_cap_hours': '补偿上限小时',
                                                                       'stock_alert_days': '库存预警天数'}[k], lo, hi))
    try:
        factor = Decimal(f.get('sla_factor') or '')
        assert Decimal('0.5') <= factor <= Decimal('10')
    except (InvalidOperation, AssertionError):
        return back('/admin/ops', err='补偿倍数请填 0.5 到 10 之间的数字')
    site_key = (f.get('turnstile_site_key') or '').strip()
    if len(site_key) > 100 or any(c.isspace() for c in site_key):
        return back('/admin/ops', err='Turnstile 站点密钥格式不对')
    for k in ('heartbeat_url', 'log_ship_url'):
        if not _https((f.get(k) or '').strip()):
            return back('/admin/ops', err='监控和日志的地址需要以 https:// 开头')
    if f.get('turnstile_on') and not (site_key and (f.get('turnstile_secret') or store.get(db, 'turnstile_secret'))):
        return back('/admin/ops', err='开启人机验证前，请先填好站点密钥（Site Key）和密钥（Secret Key）')
    before = {k: store.get(db, k) for k in ('turnstile_on', 'sla_on', 'log_ship_on', 'log_ship_url')}
    store.put(db, 'turnstile_on', '1' if f.get('turnstile_on') else '0')
    store.put(db, 'turnstile_site_key', site_key)
    store.put(db, 'turnstile_secret', f.get('turnstile_secret'))            # empty keeps the stored one
    store.put(db, 'sla_on', '1' if f.get('sla_on') else '0')
    for k, v in vals.items():
        store.put(db, k, v)
    store.put(db, 'sla_factor', str(factor.normalize()))
    for k, n in (('invoice_company', 160), ('invoice_tax_id', 64), ('invoice_email', 254), ('invoice_address', 500), ('invoice_note', 500)):
        store.put(db, k, (f.get(k) or '').replace('\r\n', '\n')[:n])
    if f.get('heartbeat_url_clear'):
        from ..models import Setting
        row = db.get(Setting, 'heartbeat_url')
        if row:
            db.delete(row)
    else:
        store.put(db, 'heartbeat_url', (f.get('heartbeat_url') or '').strip())
    store.put(db, 'log_ship_on', '1' if f.get('log_ship_on') else '0')
    store.put(db, 'log_ship_url', (f.get('log_ship_url') or '').strip())
    store.put(db, 'log_ship_token', f.get('log_ship_token'))
    monitor._conf['at'] = 0.0
    audit(db, request, 'ops_settings', None, 'turnstile=%s sla=%s/%s/%s/%s ship=%s' % (
        store.get(db, 'turnstile_on'), store.get(db, 'sla_on'), vals['sla_min_minutes'], factor, vals['sla_cap_hours'], store.get(db, 'log_ship_on')))
    changed = [k for k, v in before.items() if store.get(db, k) != v]
    if changed:
        names = {'turnstile_on': '人机验证开关', 'sla_on': '故障补偿开关', 'log_ship_on': '日志外送开关', 'log_ship_url': '日志外送地址'}
        alarm(db, request, '<b>修改了运营设置</b>\n改动：%s' % '、'.join(names[k] for k in changed))
    db.commit()
    return back('/admin/ops', ok='运营设置已保存')


# ---------- 价格 ----------

PROVIDERS = {'gpt': 'ChatGPT', 'claude': 'Claude', 'gemini': 'Gemini'}
HOSTING = {'Mac mini': 'Mac mini 托管', 'Mac Studio': 'Mac Studio 托管', 'desktop': '台式电脑托管'}


def _price_rows(p):
    """Base monthly rent of every chip, with what the cheapest configuration costs."""
    cat = {(m['model'], c['chip']): c for m in pricing.catalog()['mac'] for c in m['chips']}
    rows = []
    for mi, m in enumerate(p['mac']):
        for ci, c in enumerate(m['chips']):
            rows.append({'mi': mi, 'ci': ci, 'model': m['model'], 'chip': c['chip'], 'monthly': c.get('monthly'),
                         'apple': c['variants'][0][2], 'base': (cat.get((m['model'], c['chip'])) or {}).get('base')})
    return rows


@router.get('/prices', response_class=HTMLResponse)
def prices_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    p = pricing.load()
    over = bool(store.get(db, 'prices_override')) and pricing.override() is not None
    return render(request, 'prices.html', nav='prices', p=p, rows=_price_rows(p), over=over, providers=PROVIDERS, hosting=HOSTING,
                  raw=json.dumps(p, ensure_ascii=False, indent=1))


def _num(s, lo, hi):
    v = Decimal((s or '').replace(',', '').replace('$', '').strip())
    if not Decimal(lo) <= v <= Decimal(hi):
        raise InvalidOperation
    return float(v) if v != v.to_integral_value() else int(v)


def _diff(a, b, path=''):
    """Human list of what changed between two price lists (for the operation log)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k != '_readme':
                out += _diff(a.get(k), b.get(k), '%s.%s' % (path, k) if path else str(k))
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            out += _diff(x, y, '%s[%d]' % (path, i))
    elif a != b:
        out.append('%s: %s → %s' % (path, json.dumps(a, ensure_ascii=False), json.dumps(b, ensure_ascii=False)))
    return out


@router.post('/prices')
async def prices_save(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    bad = deny(me, 'money')
    if bad:
        return back('/admin/prices', err=bad)
    f = await form(request)
    bad = step_up(request, f, me)
    if bad:
        return back('/admin/prices', err=bad)
    act = f.get('action')
    old = pricing.load()
    if act == 'reset':
        from ..models import Setting
        row = db.get(Setting, 'prices_override')
        if row:
            db.delete(row)
        audit(db, request, 'prices_reset', None, '恢复为 tools/prices.json')
        alarm(db, request, '<b>价格恢复为价格文件</b>（tools/prices.json）')
        db.commit()
        pricing.forget()
        return back('/admin/prices', ok='已恢复为价格文件里的价格')
    if act == 'json':
        try:
            new = json.loads(f.get('raw') or '')
        except ValueError as e:
            return back('/admin/prices', err='JSON 格式不对：%s' % e)
    else:
        new = copy.deepcopy(old)
        try:
            new['divisor'] = _num(f.get('divisor'), 1, 100)
            new['option_multiplier'] = {'memory': _num(f.get('mult_memory'), '0.1', 10), 'storage': _num(f.get('mult_storage'), '0.1', 10)}
            for t in new['terms']:
                t[1] = _num(f.get('term_%d' % t[0]), '0.3', 1)
            for r in _price_rows(new):
                v = (f.get('monthly_%d_%d' % (r['mi'], r['ci'])) or '').strip()
                chip = new['mac'][r['mi']]['chips'][r['ci']]
                if v:
                    chip['monthly'] = _num(v, 10, 20000)
                else:
                    chip.pop('monthly', None)          # empty: Apple's price / divisor
            for prov, tiers in new['ai'].items():
                new['ai_markup'][prov] = _num(f.get('markup_%s' % prov), '0.5', 5)
                for i, tier in enumerate(tiers):
                    tier[2] = _num(f.get('ai_%s_%d' % (prov, i)), 1, 5000)
            new['ai_guarantee_extra'] = _num(f.get('guard_extra'), 0, 5)
            for k in list((new.get('hosting') or {})):
                new['hosting'][k] = _num(f.get('hosting_%s' % k.replace(' ', '_')), 0, 10000)
        except (InvalidOperation, ValueError, KeyError, IndexError):
            return back('/admin/prices', err='有一项价格填得不对：请检查数字和范围（例如期限倍数要在 0.3 到 1 之间）')
    problems = pricing.validate(new)
    if problems:
        return back('/admin/prices', err='价格没有保存，有问题：%s' % '；'.join(problems)[:400])
    changes = _diff(old, new)
    if not changes:
        return back('/admin/prices', ok='价格没有变化')
    store.put(db, 'prices_override', json.dumps(new, ensure_ascii=False))
    audit(db, request, 'prices_edit', None, '\n'.join(changes)[:4000])
    alarm(db, request, '<b>修改了价格</b>\n%s' % '\n'.join(c.replace('<', '&lt;') for c in changes[:12]) + ('\n……共 %d 处' % len(changes) if len(changes) > 12 else ''))
    db.commit()
    pricing.forget()
    return back('/admin/prices', ok='价格已保存，网站和 API 立即按新价格报价（%d 处改动）' % len(changes))


# ---------- 库存预测 and spare machines ----------

@router.get('/stock', response_class=HTMLResponse)
def stock_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    fc = stock.forecast(db)
    spares = db.execute(select(Machine).where(Machine.spare.is_(True)).order_by(Machine.model, Machine.id)).scalars().all()
    free = db.execute(select(Machine).where(Machine.status == 'available', Machine.spare.is_(False)).order_by(Machine.model, Machine.id)).scalars().all()
    alert = int(store.get(db, 'stock_alert_days') or 0)
    cap = max(60, alert * 3)          # bars stop here so one slow seller does not flatten the rest
    bars, idle = [], []
    for r in sorted((r for r in fc['rows'] if r['sold']), key=lambda r: r['days_left'] if r['days_left'] is not None else 1e9):
        p = r['spec'].split('|')
        name = '%s %s %sGB' % (p[0].replace('Mac ', ''), p[1], _size_gb(p[4])) if len(p) == 6 else r['spec']
        d = r['days_left']
        if d is None:                 # nothing sold in 30 days: no rate to divide by
            idle.append(name)
            continue
        bars.append({'name': name, 'value': min(d, cap), 'warn': d < alert,
                     'label': '没货了' if d <= 0 else ('%g 天' % d if d < cap else '%d 天以上' % cap)})
    buy = [r for r in fc['rows'] if r['buy']]
    return render(request, 'stock.html', nav='stock', fc=fc, spares=spares, free=free, alert_days=alert,
                  speclabel=_speclabel, bars=bars, idle=idle, buy=buy, cap=cap)


def _size_gb(v):
    try:
        return int(v)
    except ValueError:
        return v


@router.post('/machines/{mid:int}/spare')
async def machine_spare(mid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    nxt = f.get('next') if (f.get('next') or '').startswith('/admin/') else '/admin/stock'
    bad = deny(me, 'fleet')
    if bad:
        return back(nxt, err=bad)
    m = db.execute(select(Machine).where(Machine.id == mid).with_for_update()).scalar_one_or_none()
    if not m:
        return back(nxt, err='机器不存在')
    m.spare = f.get('spare') == '1'
    audit(db, request, 'machine_spare', 'machine:%d' % m.id, '设为备用机' if m.spare else '取消备用')
    db.commit()
    if not m.spare and m.status == 'available':
        from .. import fulfill
        fulfill.serve_preorders(db)
        db.commit()
    return back(nxt, ok='%s 已%s' % (m.label, '设为备用机，不再卖给新订单' if m.spare else '恢复为现货，可以卖给新订单'))


# ---------- compensation on a rental ----------

@router.post('/devices/{did:int}/compensation')
async def device_compensation(did: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    url = '/admin/devices/%d' % did
    bad = deny(me, 'money')                  # rental time is money
    if bad:
        return back(url, err=bad)
    if f.get('action') == 'revoke':
        c = db.execute(select(Compensation).where(Compensation.id == int(f.get('cid') or 0), Compensation.device_id == did)
                       .with_for_update()).scalar_one_or_none()
        if not c or not sla.revoke(db, c, me.id):
            return back(url, err='这条补偿不存在或已经撤销')
        db.commit()
        return back(url, ok='已撤销补偿，到期时间往回调了 %d 小时' % c.hours)
    d = db.execute(select(Device).where(Device.id == did).with_for_update()).scalar_one_or_none()
    if not d or d.status not in ('active', 'expired'):
        return back(url, err='只有使用中或刚到期的设备可以补偿')
    try:
        hours = int(f.get('hours') or '')
        assert 1 <= hours <= 2160
    except (ValueError, AssertionError):
        return back(url, err='补偿小时数请填 1 到 2160 之间的整数')
    sla.give(db, d, hours, 'manual', note=f.get('note'), actor_id=me.id)
    db.commit()
    from .. import mailer
    mailer.kick()
    return back(url, ok='已补偿 %d 小时，已发邮件通知客户' % hours)


# ---------- receipts ----------

@router.get('/invoices/{no}', response_class=HTMLResponse)
def invoice_view(no: str, lang: str = 'zh-CN', db: DB = Depends(get_db), me: User = Depends(admin)):
    inv = db.execute(select(Invoice).where(Invoice.no == no[:32])).scalar_one_or_none()
    if not inv:
        return PlainTextResponse('Not Found', status_code=404)
    return HTMLResponse(receipts.render(inv, lang), headers={'Content-Security-Policy': receipts.CSP})


# ---------- Webhook ----------

@router.get('/webhooks', response_class=HTMLResponse)
def webhooks_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'owner')
    hooks = db.execute(select(Webhook).order_by(Webhook.enabled, Webhook.fails.desc(), Webhook.id)).scalars().all()
    failed = db.execute(select(WebhookDelivery).where(WebhookDelivery.status != 'sent').order_by(WebhookDelivery.id.desc()).limit(50)).scalars().all()
    queued = db.execute(select(func.count()).select_from(WebhookDelivery).where(WebhookDelivery.status == 'queued')).scalar_one()
    return render(request, 'webhooks.html', nav='webhooks', hooks=hooks, failed=failed, queued=queued, events=webhooks.EVENTS)


@router.post('/webhooks/{hid:int}')
async def webhook_action(hid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'owner')
    f = await form(request)
    w = db.get(Webhook, hid, with_for_update=True)
    if not w:
        return back('/admin/webhooks', err='不存在')
    bad = step_up(request, f, me)
    if bad:
        return back('/admin/webhooks', err=bad)
    if f.get('action') == 'replay':
        from ..api.v1 import message
        try:
            webhooks.replay(db, w.user_id, w.id, f.get('event_id') or '', actor_id=me.id)
        except webhooks.WebhookError as exc:
            return back('/admin/webhooks', err=message(str(exc)))
        db.commit()
        return back('/admin/webhooks', ok='已用原投递编号重新排队')
    if f.get('action') == 'disable':
        w.enabled, w.disabled_reason = False, '后台停用'
    elif f.get('action') == 'enable':
        w.enabled, w.disabled_reason, w.fails = True, None, 0
    else:
        return back('/admin/webhooks', err='未知操作')
    audit(db, request, 'webhook_' + f['action'], 'webhook:%d' % w.id)
    db.commit()
    return back('/admin/webhooks', ok='已%s' % ('停用' if not w.enabled else '启用'))


# ---------- 报表导出 ----------

REPORTS = {
    'orders': ('Mac 订单明细', '每笔 Mac 订单：配置、租期、价格拆分、折扣、实付、退款、付款方式、收据号'),
    'cards': ('点卡订单明细', '每笔点卡订单：商品、规格、数量、实付、成本和毛利、退款、付款方式、是否免注册、客户查看时间、收据号'),
    'payments': ('收款流水', '实际收到的钱：支付宝 / USDT 付款的 Mac 订单、点卡订单和充值，以及后台登记的线下收款（余额付款不重复计入）'),
    'refunds': ('退款记录', '有退款的 Mac 订单和点卡订单：退款金额、退到哪里、凭证'),
    'ledger': ('余额明细', '所有客户的余额变动：充值、扣款、退款、人工调整'),
    'monthly': ('月度收入', '按北京时间每月汇总：净收入（扣除退款）= 机器租金 + AI 订阅 + 点卡；新租、续费和点卡订单笔数；点卡毛利'),
    'invoices': ('收据', '已开出的收据：编号、日期、客户、开票抬头、金额'),
    'users': ('客户', '客户列表：注册时间、余额、欠费额度、累计消费、在租设备、API 权限、开票抬头（包含个人信息，导出会通知管理员）'),
    'devices': ('租用设备', '每个租用：客户、配置、机器、起止时间、自动续费'),
    'machines': ('机器', '机器库存：配置、状态、备用机、代理、采购成本（人民币）、累计净收入（美元）'),
    'compensations': ('故障补偿', '自动和手动补偿：离线时间、补偿小时、是否撤销'),
}


def _day(s, default):
    try:
        return datetime.strptime(s, '%Y-%m-%d').replace(tzinfo=CST)
    except (TypeError, ValueError):
        return default


@router.get('/reports', response_class=HTMLResponse)
def reports_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    today = now().astimezone(CST).date()
    return render(request, 'reports.html', nav='reports', reports=REPORTS, since=today.replace(day=1).isoformat(), until=today.isoformat())


def _money(c):
    return '' if c is None else '%.2f' % (c / 100)


def _csv(name, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    for r in rows:
        cells = ['' if c is None else str(c) for c in r]
        # a leading = + - @ (or tab / CR) would be run as a formula by spreadsheet apps; plain negative numbers stay numbers
        w.writerow(["'" + c if c[:1] in ('=', '+', '@', '\t', '\r') or (c[:1] == '-' and not _is_number(c)) else c for c in cells])
    return Response('﻿' + buf.getvalue(), media_type='text/csv; charset=utf-8',
                    headers={'Content-Disposition': 'attachment; filename="macyun-%s.csv"' % name})


def _is_number(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def _spec(x):
    return '%s %s %dC/%dG %dGB %dGB' % (x.model, x.chip, x.cpu, x.gpu, x.memory_gb, x.storage_gb)


@router.get('/reports/{kind}.csv')
def report_csv(kind: str, request: Request, since: str = '', until: str = '', db: DB = Depends(get_db), me: User = Depends(admin)):
    if kind not in REPORTS:
        return PlainTextResponse('Not Found', status_code=404)
    bad = deny(me, 'money')
    if bad:
        return back('/admin/reports', err=bad)
    t0 = _day(since, datetime(2000, 1, 1, tzinfo=CST))
    t1 = _day(until, now().astimezone(CST)) + timedelta(days=1)          # until is inclusive
    rows, header = [], []
    inv_of = dict(db.execute(select(Invoice.order_id, Invoice.no).where(Invoice.order_id.is_not(None))).all())
    cinv = dict(db.execute(select(Invoice.card_order_id, Invoice.no).where(Invoice.card_order_id.is_not(None))).all())
    if kind == 'cards':
        header = ['order_no', 'created_at', 'paid_at', 'delivered_at', 'status', 'email', 'guest', 'product', 'value', 'qty', 'unit_price_usd',
                  'total_usd', 'refunded_usd', 'net_usd', 'cost_usd', 'margin_usd', 'pay_method', 'charged_cny', 'rate', 'trade_no', 'receipt_no',
                  'first_viewed_at']
        for c in db.execute(select(CardOrder).where(CardOrder.created_at >= t0, CardOrder.created_at < t1).order_by(CardOrder.id)).scalars():
            net = c.total - (c.refund_amount or 0)
            sent = c.status == 'delivered'
            rows.append([c.no, _dt(c.created_at, '%Y-%m-%d %H:%M:%S'), _dt(c.paid_at, '%Y-%m-%d %H:%M:%S') if c.paid_at else '',
                         _dt(c.delivered_at, '%Y-%m-%d %H:%M:%S') if c.delivered_at else '', c.status, c.user.email, 'yes' if c.guest else '',
                         c.product_name, c.sku_label, c.qty, _money(c.price), _money(c.total), _money(c.refund_amount or 0),
                         _money(net) if c.paid_at else '', _money(c.cost) if sent else '', _money(net - c.cost) if sent else '',
                         PAY_METHOD.get(c.pay_method, c.pay_method), '%.2f' % (c.total_cny / 100) if c.total_cny else '', c.rate, c.trade_no or '',
                         cinv.get(c.id, ''), _dt(c.revealed_at, '%Y-%m-%d %H:%M:%S') if c.revealed_at else ''])
    elif kind == 'orders':
        header = ['order_no', 'created_at', 'paid_at', 'status', 'type', 'email', 'spec', 'months', 'machine_monthly_usd', 'rent_usd',
                  'discount_usd', 'discount_source', 'discount_code', 'ai_monthly_usd', 'ai_discount_usd', 'total_usd', 'refunded_usd', 'net_usd',
                  'pay_method', 'charged_cny', 'rate', 'trade_no', 'receipt_no', 'machine', 'via_api']
        q = select(Order).where(Order.created_at >= t0, Order.created_at < t1).order_by(Order.id)
        for o in db.execute(q).scalars():
            m = db.get(Machine, o.machine_id) if o.machine_id else None
            rows.append([o.no, _dt(o.created_at, '%Y-%m-%d %H:%M:%S'), _dt(o.paid_at, '%Y-%m-%d %H:%M:%S') if o.paid_at else '', o.status, o.kind,
                         o.user.email, _spec(o), o.months, _money(o.machine_monthly), _money(o.rent), _money(o.discount), o.discount_source or '',
                         o.discount_code or '', _money(o.ai_monthly), _money(o.ai_discount or 0), _money(o.total), _money(o.refund_amount or 0),
                         _money(o.total - (o.refund_amount or 0)) if o.paid_at else '', PAY_METHOD.get(o.pay_method, o.pay_method),
                         '%.2f' % (o.total_cny / 100) if o.total_cny else '', o.rate, o.trade_no or '', inv_of.get(o.id, ''), m.label if m else '',
                         'yes' if o.api_key_id else ''])
    elif kind == 'payments':
        header = ['time', 'type', 'no', 'email', 'method', 'usd', 'cny', 'rate', 'trade_no', 'receipt_no']
        tinv = dict(db.execute(select(Invoice.topup_id, Invoice.no).where(Invoice.topup_id.is_not(None))).all())
        items = []
        for o in db.execute(select(Order).where(Order.paid_at >= t0, Order.paid_at < t1, Order.pay_method.in_(('alipay', 'usdt', 'wxpay', 'manual')),
                                                Order.total > 0)).scalars():
            items.append((o.paid_at, ['order', o.no, o.user.email, PAY_METHOD.get(o.pay_method, o.pay_method), _money(o.total),
                                      '%.2f' % (o.total_cny / 100) if o.total_cny else '', o.rate, o.trade_no or '', inv_of.get(o.id, '')]))
        for c in db.execute(select(CardOrder).where(CardOrder.paid_at >= t0, CardOrder.paid_at < t1, CardOrder.pay_method.in_(('alipay', 'usdt')),
                                                    CardOrder.total > 0)).scalars():
            items.append((c.paid_at, ['card', c.no, c.user.email, PAY_METHOD.get(c.pay_method, c.pay_method), _money(c.total),
                                      '%.2f' % (c.total_cny / 100) if c.total_cny else '', c.rate, c.trade_no or '', cinv.get(c.id, '')]))
        for tp in db.execute(select(TopUp).where(TopUp.paid_at >= t0, TopUp.paid_at < t1, TopUp.status == 'paid')).scalars():
            items.append((tp.paid_at, ['topup', tp.no, tp.user.email, PAY_METHOD.get(tp.pay_method, tp.pay_method), _money(tp.amount),
                                       '%.2f' % (tp.amount_cny / 100) if tp.amount_cny else '', tp.rate, tp.trade_no or '', tinv.get(tp.id, '')]))
        rows = [[_dt(t, '%Y-%m-%d %H:%M:%S')] + r for t, r in sorted(items, key=lambda x: x[0])]
    elif kind == 'refunds':
        header = ['refund_id', 'order_no', 'email', 'refunded_at', 'pay_method', 'refund_usd', 'destination', 'refund_ref']
        items = []
        q = (select(FinancialApproval, Order.no, User.email, Order.pay_method)
             .join(Order, Order.no == FinancialApproval.target).join(User, Order.user_id == User.id)
             .where(FinancialApproval.action == 'refund', FinancialApproval.approved_at >= t0, FinancialApproval.approved_at < t1)
             .order_by(FinancialApproval.approved_at, FinancialApproval.id))
        for approval, no, email, method in db.execute(q):
            details = approval.details
            items.append((approval.approved_at, [approval.id, no, email, _dt(approval.approved_at, '%Y-%m-%d %H:%M:%S'),
                          PAY_METHOD.get(method, method), _money(details['amount']), details['to'], details['ref']]))
        card_refunds = (select(AuditLog, CardOrder, User.email)
                        .join(CardOrder, CardOrder.no == AuditLog.target).join(User, User.id == CardOrder.user_id)
                        .where(AuditLog.action == 'card_refund', AuditLog.created_at >= t0, AuditLog.created_at < t1,
                               CardOrder.refund_amount > 0).order_by(AuditLog.created_at, AuditLog.id))
        for entry, card, email in db.execute(card_refunds):
            to_balance = card.refund_ref == '余额'
            items.append((entry.created_at, ['card-%d' % entry.id, card.no, email, _dt(entry.created_at, '%Y-%m-%d %H:%M:%S'),
                          PAY_METHOD.get(card.pay_method, card.pay_method), _money(card.refund_amount),
                          'balance' if to_balance else 'original', '' if to_balance else card.refund_ref or '']))
        rows = [row for _, row in sorted(items, key=lambda item: item[0])]
    elif kind == 'ledger':
        header = ['id', 'time', 'email', 'type', 'amount_usd', 'balance_after_usd', 'order_no', 'topup_no', 'admin', 'note']
        for x in db.execute(select(BalanceTxn).where(BalanceTxn.created_at >= t0, BalanceTxn.created_at < t1).order_by(BalanceTxn.id)).scalars():
            u = db.get(User, x.user_id)
            rows.append([x.id, _dt(x.created_at, '%Y-%m-%d %H:%M:%S'), u.email if u else '', x.kind, _money(x.amount), _money(x.balance_after),
                         x.order.no if x.order else x.card_order.no if x.card_order else '', x.topup.no if x.topup else '',
                         x.actor.email if x.actor else '', x.note or ''])
    elif kind == 'monthly':
        header = ['month', 'net_usd', 'rent_usd', 'ai_usd', 'new_orders', 'renewals', 'refunded_usd', 'topups_usd', 'cards_usd', 'card_orders',
                  'cards_margin_usd']
        months = {}
        blank = lambda: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        for o in db.execute(select(Order).where(Order.paid_at >= t0, Order.paid_at < t1, Order.status.in_(revenue.PAID + ('refunded',)))).scalars():
            k = o.paid_at.astimezone(CST).strftime('%Y-%m')
            r = months.setdefault(k, blank())
            rent = o.rent - o.discount
            r[0] += o.total
            r[1] += rent
            r[2] += o.total - rent
            r[3 if o.kind == 'new' else 4] += 1
        refunds = (select(FinancialApproval, Order)
                   .join(Order, Order.no == FinancialApproval.target)
                   .where(FinancialApproval.action == 'refund', FinancialApproval.approved_at >= t0, FinancialApproval.approved_at < t1))
        for approval, order in db.execute(refunds):
            r = months.setdefault(approval.approved_at.astimezone(CST).strftime('%Y-%m'), blank())
            amount = approval.details['amount']
            rent = amount * (order.rent - order.discount) // order.total if order.total > 0 else 0
            r[0] -= amount
            r[1] -= rent
            r[2] -= amount - rent
            r[5] += amount
        for tp in db.execute(select(TopUp).where(TopUp.paid_at >= t0, TopUp.paid_at < t1, TopUp.status == 'paid')).scalars():
            months.setdefault(tp.paid_at.astimezone(CST).strftime('%Y-%m'), blank())[6] += tp.amount
        for c in db.execute(select(CardOrder).where(CardOrder.paid_at >= t0, CardOrder.paid_at < t1,
                                                    CardOrder.status.in_(revenue.PAID + ('refunded',)))).scalars():
            r = months.setdefault(c.paid_at.astimezone(CST).strftime('%Y-%m'), blank())
            net = c.total - (c.refund_amount or 0)
            r[0] += net                      # net income is the three parts together
            r[5] += c.refund_amount or 0
            r[7] += net
            if c.status in revenue.PAID:
                r[8] += 1
            if c.status == 'delivered':      # the cards an order got, and so their cost, are known once it is delivered
                r[9] += net - (c.cost or 0)
        rows = [[k, _money(r[0]), _money(r[1]), _money(r[2]), r[3], r[4], _money(r[5]), _money(r[6]), _money(r[7]), r[8], _money(r[9])]
                for k, r in sorted(months.items())]
    elif kind == 'invoices':
        header = ['receipt_no', 'issued_at', 'type', 'email', 'amount_usd', 'order_no', 'topup_no', 'bill_company', 'bill_name', 'bill_tax_id']
        # order_no: the Mac order (MB…) or card order (CD…) the receipt is for
        for i in db.execute(select(Invoice).where(Invoice.issued_at >= t0, Invoice.issued_at < t1).order_by(Invoice.id)).scalars():
            b = i.billing or {}
            rows.append([i.no, _dt(i.issued_at, '%Y-%m-%d %H:%M:%S'), i.kind, i.user.email, _money(i.amount),
                         i.order.no if i.order else i.card_order.no if i.card_order else '',
                         i.topup.no if i.topup else '', b.get('company') or '', b.get('name') or '', b.get('tax_id') or ''])
    elif kind == 'users':
        header = ['id', 'email', 'created_at', 'last_login_at', 'status', 'lang', 'balance_usd', 'credit_limit_usd', 'spent_net_usd',
                  'active_devices', 'api_access', 'rent_discount_pct', 'ai_discount_pct', 'bill_company', 'bill_tax_id']
        spent = {}
        for cls in (Order, CardOrder):          # Macs and cards together, net of refunds
            for uid, v in db.execute(select(cls.user_id, func.sum(cls.total - func.coalesce(cls.refund_amount, 0)))
                                     .where(cls.paid_at.is_not(None)).group_by(cls.user_id)).all():
                spent[uid] = spent.get(uid, 0) + int(v or 0)
        active = dict(db.execute(select(Device.user_id, func.count()).where(Device.status == 'active').group_by(Device.user_id)).all())
        for u in db.execute(select(User).where(User.role == 'user', User.created_at < t1).order_by(User.id)).scalars():
            rows.append([u.id, u.email, _dt(u.created_at, '%Y-%m-%d %H:%M:%S'), _dt(u.last_login_at, '%Y-%m-%d %H:%M:%S') if u.last_login_at else '',
                         u.status, u.lang, _money(u.balance), _money(u.credit_limit), _money(int(spent.get(u.id) or 0)), active.get(u.id, 0),
                         u.api_access, u.rent_discount_pct or '', u.ai_discount_pct or '', u.bill_company or '', u.bill_tax_id or ''])
        alarm(db, request, '<b>导出了客户列表</b>（%d 位客户，含邮箱等个人信息）' % len(rows))
    elif kind == 'devices':
        header = ['device_id', 'email', 'spec', 'status', 'machine', 'starts_at', 'ends_at', 'auto_renew', 'order_no']
        for d in db.execute(select(Device).where(Device.created_at < t1).order_by(Device.id)).scalars():
            rows.append([d.id, d.user.email, _spec(d), d.status, d.machine.label if d.machine else '', _dt(d.starts_at) if d.starts_at else '',
                         _dt(d.ends_at) if d.ends_at else '', 'yes' if d.auto_renew else '', d.order.no if d.order else ''])
    elif kind == 'machines':
        header = ['id', 'label', 'serial', 'spec', 'status', 'spare', 'agent_version', 'last_seen', 'cost_cny', 'purchased_at', 'net_revenue_usd']
        per = revenue.per_machine(db)
        for m in db.execute(select(Machine).order_by(Machine.id)).scalars():
            rev = per.get(m.id) or {}
            rows.append([m.id, m.label, m.serial or '', _spec(m), m.status, 'yes' if m.spare else '', m.agent_version or '',
                         _dt(m.agent_seen_at) if m.agent_seen_at else '', '%.2f' % (m.cost_cny / 100) if m.cost_cny else '',
                         _dt(m.purchased_at, '%Y-%m-%d') if m.purchased_at else '', _money(rev.get('total', 0))])
    elif kind == 'compensations':
        header = ['time', 'email', 'device_id', 'machine', 'kind', 'outage_from', 'outage_to', 'downtime_minutes', 'hours', 'revoked_at', 'note']
        for c in db.execute(select(Compensation).where(Compensation.created_at >= t0, Compensation.created_at < t1).order_by(Compensation.id)).scalars():
            m = db.get(Machine, c.machine_id) if c.machine_id else None
            rows.append([_dt(c.created_at), c.user.email, c.device_id, m.label if m else '', c.kind, _dt(c.outage_from) if c.outage_from else '',
                         _dt(c.outage_to) if c.outage_to else '', c.minutes, c.hours, _dt(c.revoked_at) if c.revoked_at else '', c.note or ''])
    audit(db, request, 'report_export', kind, '%s ~ %s, %d 行' % (since or '最早', until or '今天', len(rows)))
    db.commit()
    return _csv(kind, header, rows)

