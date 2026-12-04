"""Stock and spare machines: how long each configuration will last, and when to buy more.

For every configuration that is sold, rented or waiting:
  in stock      deliverable now (fleet.deliverable: free, online, open, not a spare)
  spares        free machines kept back for replacing a customer's broken Mac (Machine.spare)
  coming        machines in set-up or maintenance (they become stock soon)
  demand        new rentals paid in the last 30 days, per day
  returns       rentals ending in the next 30 days without automatic renewal, times the share of rentals that were
                not renewed in the last 90 days (all configurations together, so a few orders do not swing it)
  days left     in stock / demand per day
  to buy        what the next 30 days need (demand + waiting pre-orders) minus what there will be (stock, coming, returns)

The hourly check warns in Telegram (异常提醒) once a day per configuration that has fewer days left than
stock_alert_days, or pre-orders waiting with nothing in stock."""
import json
import math
from collections import defaultdict
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from . import fleet, notify, pricing, store
from .models import Device, Machine, Order, now, spec_key


def renewal_rate(db: DB, days=90):
    """Share of rentals that reached their end in the last `days` and were renewed (0..1), None without data."""
    since = now() - timedelta(days=days)
    renewed = db.execute(select(func.count()).select_from(Order).where(Order.kind == 'renew', Order.paid_at > since)).scalar_one()
    ended = db.execute(select(func.count()).select_from(Device).where(Device.status.in_(('expired', 'released')),
                                                                       Device.ends_at > since, Device.ends_at < now())).scalar_one()
    if renewed + ended == 0:
        return None
    return renewed / (renewed + ended)


def forecast(db: DB):
    t = now()
    rows = defaultdict(lambda: {'stock': 0, 'spares': 0, 'rented': 0, 'coming': 0, 'sold30': 0, 'waiting': 0, 'ending30': 0,
                                'ending30_auto': 0})
    deliverable = {r[0] for r in db.execute(select(Machine.id).where(fleet.deliverable(db))).all()}
    for m in db.execute(select(Machine)).scalars():
        r = rows[m.spec_key]
        if m.id in deliverable:
            r['stock'] += 1
        elif m.status == 'available' and m.spare:
            r['spares'] += 1
        elif m.status == 'rented':
            r['rented'] += 1
        elif m.status in ('setup', 'maintenance', 'available'):
            r['coming'] += 1                      # available but offline / locked counts as coming back
    for o in db.execute(select(Order).where(Order.kind == 'new', Order.paid_at > t - timedelta(days=30))).scalars():
        rows[o.spec_key]['sold30'] += 1
    for o in db.execute(select(Order).where(Order.status == 'preorder')).scalars():
        rows[o.spec_key]['waiting'] += 1
    for d in db.execute(select(Device).where(Device.status == 'active', Device.ends_at < t + timedelta(days=30))).scalars():
        k = spec_key(d.model, d.chip, d.cpu, d.gpu, d.memory_gb, d.storage_gb)
        rows[k]['ending30'] += 1
        rows[k]['ending30_auto'] += 1 if d.auto_renew else 0
    rate = renewal_rate(db)
    keep = 1 - (rate if rate is not None else 0.7)        # without history, assume 70 % renew
    sold = {spec_key(*s) for s in pricing.all_specs()}
    out = []
    for k, r in rows.items():
        if not any((r['stock'], r['spares'], r['rented'], r['coming'], r['sold30'], r['waiting'])):
            continue
        daily = r['sold30'] / 30
        returns = (r['ending30'] - r['ending30_auto']) * keep
        need = daily * 30 + r['waiting']
        have = r['stock'] + r['coming'] + returns
        out.append(dict(r, spec=k, sold=k in sold, daily=round(daily, 2), returns=round(returns, 1),
                        days_left=(round(r['stock'] / daily, 1) if daily else None), buy=max(0, math.ceil(need - have - 1e-9))))
    out.sort(key=lambda x: (x['buy'] == 0, x['days_left'] if x['days_left'] is not None else 1e9, x['spec']))
    return {'rows': out, 'renewal_rate': rate}


def alert_low(db: DB):
    """Telegram warning, once a day per configuration. Returns how many were sent."""
    try:
        limit = max(1, int(store.get(db, 'stock_alert_days')))
    except ValueError:
        limit = 7
    try:
        sent = json.loads(store.get(db, 'stock_alerted') or '{}')
    except ValueError:
        sent = {}
    today = now().date().isoformat()
    n = 0
    for r in forecast(db)['rows']:
        low = (r['days_left'] is not None and r['days_left'] < limit) or (r['waiting'] and not r['stock'])
        if not low or sent.get(r['spec']) == today:
            continue
        sent[r['spec']] = today
        p = r['spec'].split('|')
        what = '%s %s · %sGB · %sGB' % (p[0], p[1], p[4], p[5]) if len(p) == 6 else r['spec']
        notify.alert(db, '<b>库存快不够了</b>\n%s\n现货 %d 台，近 30 天每天卖出约 %.1f 台%s%s\n建议补货 %d 台（后台「库存预测」）。' % (
            notify.e(what), r['stock'], r['daily'], '，约 %.0f 天卖完' % r['days_left'] if r['days_left'] is not None else '',
            '，%d 个预定在等' % r['waiting'] if r['waiting'] else '', r['buy']))
        n += 1
    if n:
        store.put(db, 'stock_alerted', json.dumps({k: v for k, v in sent.items() if v == today}))
    return n
