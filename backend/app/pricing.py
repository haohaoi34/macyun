"""Server-side prices. Reads the same prices.json as the website and follows exactly the same rules as the
configurator script (tools/order_script.js), so the amount charged always matches the amount shown.
All amounts are integer US cents."""
import json
from decimal import ROUND_HALF_UP, Decimal

from .config import settings


class PriceError(ValueError):
    """The requested configuration does not exist. code is a key the frontend translates."""
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def half_up(x):
    return int(Decimal(str(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _times(c, factor):
    return int((Decimal(c) * Decimal(str(factor))).quantize(Decimal(1), rounding=ROUND_HALF_UP))


_cache = {}


def load():
    """prices.json, re-read when the file changes, so a price change needs no restart."""
    import os
    path = settings.prices_path
    mtime = os.path.getmtime(path)
    if _cache.get('mtime') != mtime:
        _cache['data'] = json.load(open(path, encoding='utf-8'))
        _cache['mtime'] = mtime
    return _cache['data']


def catalog():
    """The catalogue in cents per month, in the same shape the configurator script uses."""
    p = load()
    div = p['divisor']
    mult = p.get('option_multiplier', {'memory': 1, 'storage': 1})
    cents = lambda usd: round(usd * 100 / div)
    mac = []
    for m in p['mac']:
        chips = []
        for c in m['chips']:
            apple_base = cents(c['variants'][0][2])
            base = int(round(c['monthly'] * 100)) if 'monthly' in c else apple_base
            chips.append({'chip': c['chip'], 'base': base,
                          'variants': [[v[0], v[1], cents(v[2]) - apple_base] for v in c['variants']],
                          'memory': [[x[0], cents(x[1]) * mult['memory']] + ([x[2]] if len(x) > 2 else []) for x in c['memory']],
                          'storage': [[x[0], cents(x[1]) * mult['storage']] for x in c['storage']]})
        mac.append({'model': m['model'], 'first': m['first'], 'chips': chips})
    ai = {}
    for prov, tiers in p['ai'].items():
        ai[prov] = []
        for t in tiers:
            official = int(round(t[2] * 100))
            ai[prov].append({'brand': t[0], 'name': t[1], 'split': len(t) > 3, 'official': official,
                             'price': _times(official, p['ai_markup'][prov]), 'guard': _times(official, p['ai_guarantee_extra'])})
    return {'mac': mac, 'ai': ai, 'terms': p['terms']}


def all_specs():
    """Every orderable configuration: (model, chip, cpu, gpu, memory_gb, storage_gb)."""
    out = []
    for m in catalog()['mac']:
        for c in m['chips']:
            for vi, v in enumerate(c['variants']):
                for mem in c['memory']:
                    if len(mem) > 2 and vi not in mem[2]:
                        continue
                    for ssd in c['storage']:
                        out.append((m['model'], c['chip'], v[0], v[1], mem[0], ssd[0]))
    return out


def machine_monthly(model, chip, cpu, gpu, memory_gb, storage_gb):
    cat = catalog()
    m = next((x for x in cat['mac'] if x['model'] == model), None)
    if not m:
        raise PriceError('bad_model')
    c = next((x for x in m['chips'] if x['chip'] == chip), None)
    if not c:
        raise PriceError('bad_chip')
    vi = next((i for i, v in enumerate(c['variants']) if v[0] == cpu and v[1] == gpu), None)
    if vi is None:
        raise PriceError('bad_variant')
    mem = next((x for x in c['memory'] if x[0] == memory_gb), None)
    if not mem or (len(mem) > 2 and vi not in mem[2]):
        raise PriceError('bad_memory')
    ssd = next((x for x in c['storage'] if x[0] == storage_gb), None)
    if not ssd:
        raise PriceError('bad_storage')
    return c['base'] + c['variants'][vi][2] + mem[1] + ssd[1]


def term_multiplier(months):
    t = next((t for t in catalog()['terms'] if t[0] == months), None)
    if not t:
        raise PriceError('bad_term')
    return t[1]


def ai_items(selection):
    """selection: {'gpt': {'tier': 1, 'guard': True}, ...}; tier counts from 1 as in the configurator."""
    cat = catalog()['ai']
    items = []
    for prov in ('gpt', 'claude', 'gemini'):
        s = (selection or {}).get(prov) or {}
        i = int(s.get('tier') or 0)
        if not i:
            continue
        if prov not in cat or not 1 <= i <= len(cat[prov]):
            raise PriceError('bad_ai')
        t = cat[prov][i - 1]
        guard = bool(s.get('guard'))
        items.append({'provider': prov, 'tier': i, 'brand': t['brand'], 'name': t['name'], 'split': t['split'],
                      'official': t['official'], 'price': t['price'], 'guard': guard, 'guard_price': t['guard'] if guard else 0})
    return items


def ai_monthly(items):
    return sum(x['price'] + x['guard_price'] for x in items)


def quote(model, chip, cpu, gpu, memory_gb, storage_gb, months, ai, discount=None):
    """Everything an order needs. discount: a callable (rent) -> cents off the machine rent, or None."""
    machine = machine_monthly(model, chip, cpu, gpu, memory_gb, storage_gb)
    pct = half_up(Decimal(str(term_multiplier(months))) * 100)
    rent = (machine * months * pct + 50) // 100           # half up, integer arithmetic, same as the configurator
    items = ai_items(ai)
    aim = ai_monthly(items)
    cut = min(discount(rent), rent) if discount else 0
    return {'machine_monthly': machine, 'months': months, 'full': machine * months, 'rent': rent, 'ai': items, 'ai_monthly': aim,
            'discount': cut, 'total': rent - cut + aim * months}


def to_cny(cents, rate):
    """US cents -> fen at the given CNY per USD rate, half up."""
    return half_up(Decimal(cents) * Decimal(str(rate)))
