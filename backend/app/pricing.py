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


def _num(x, lo, hi):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and lo <= x <= hi


def validate(p):
    """Problems in a prices.json, as a list of strings (empty = good). Catches typos that would sell at a wrong price."""
    bad = []
    try:
        if not _num(p.get('divisor'), 1, 100):
            bad.append('divisor')
        om = p.get('option_multiplier', {'memory': 1, 'storage': 1})
        if not (_num(om.get('memory'), 0.1, 10) and _num(om.get('storage'), 0.1, 10)):
            bad.append('option_multiplier')
        terms = p.get('terms') or []
        if not terms or [t[0] for t in terms][:1] != [1] or any(not (isinstance(t[0], int) and 1 <= t[0] <= 36 and _num(t[1], 0.3, 1)) for t in terms):
            bad.append('terms (months 1..36, multiplier 0.3..1, starting with 1 month)')
        for m in p['mac']:
            for c in m['chips']:
                where = '%s %s' % (m['model'], c['chip'])
                if 'monthly' in c and not _num(c['monthly'], 10, 20000):
                    bad.append(where + ': monthly')
                if not c['variants'] or any(not (_num(v[0], 1, 64) and _num(v[1], 1, 128) and _num(v[2], 100, 50000)) for v in c['variants']):
                    bad.append(where + ': variants')
                for key in ('memory', 'storage'):
                    rows = c[key]
                    if not rows or any(not (_num(x[0], 8, 16384) and _num(x[1], 0, 50000)) for x in rows) or rows[0][1] != 0:
                        bad.append('%s: %s (the first option must cost 0)' % (where, key))
        for prov, tiers in p['ai'].items():
            if not _num(p['ai_markup'].get(prov), 0.5, 5):
                bad.append('ai_markup.' + prov)
            if any(not _num(t[2], 1, 5000) for t in tiers):
                bad.append('ai.' + prov)
        if not _num(p.get('ai_guarantee_extra'), 0, 5):
            bad.append('ai_guarantee_extra')
        for k, v in (p.get('hosting') or {}).items():
            if not _num(v, 0, 10000):
                bad.append('hosting.' + k)
    except (KeyError, IndexError, TypeError, AttributeError) as e:
        bad.append('structure: %s %s' % (type(e).__name__, e))
    return bad


_override = {'checked': 0.0, 'text': None, 'data': None}
OVERRIDE_SECONDS = 10


def override():
    """Prices edited in the back office (store 'prices_override'), parsed, or None. Read from the database at most every
    OVERRIDE_SECONDS; the price editor calls forget() after saving so the new prices apply at once."""
    import time
    t = time.monotonic()
    if t - _override['checked'] >= OVERRIDE_SECONDS:
        _override['checked'] = t
        try:
            from .db import SessionLocal
            from .models import Setting
            db = SessionLocal()
            try:
                row = db.get(Setting, 'prices_override')
                text = row.value if row is not None else ''
            finally:
                db.close()
        except Exception:                   # no database (tooling) or a failed read: keep what we have
            return _override['data']
        if text != _override['text']:
            _override['text'] = text
            data = None
            if text:
                try:
                    data = json.loads(text)
                    if validate(data):
                        data = None
                except ValueError:
                    data = None
            _override['data'] = data
    return _override['data']


def forget():
    _override['checked'] = 0.0


def load():
    """The prices in force: the back office's edited prices when there are any, else tools/prices.json."""
    return override() or load_file()


def load_file():
    """prices.json, re-read when the file changes, so a price change needs no restart. A file that does not parse or
    fails validate() is not used: the last good prices stay in force and the admins get a security message. Without
    any good prices yet (first start), the error is raised."""
    import os
    path = settings.prices_path
    mtime = os.path.getmtime(path)
    if _cache.get('mtime') != mtime:
        try:
            data = json.load(open(path, encoding='utf-8'))
            problems = validate(data)
        except ValueError as e:
            data, problems = None, ['not valid JSON: %s' % e]
        if problems:
            from . import notify
            notify.security_once('prices', '<b>价格文件有错，没有生效</b>\ntools/prices.json：%s\n网站继续按上一次正确的价格收费。改好文件后会自动生效。'
                                 % notify.e('; '.join(problems)[:800]), minutes=30)
            if 'data' not in _cache:
                raise RuntimeError('tools/prices.json is not usable: ' + '; '.join(problems))
            _cache['mtime'] = mtime                  # do not re-read (and re-alert) the same broken file on every request
            return _cache['data']
        _cache['data'] = data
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


def hosting():
    """Colocation prices per month in US cents (shown on the website; colocation is quoted by hand)."""
    return {k: int(round(v * 100)) for k, v in (load().get('hosting') or {}).items()}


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
    """selection: {'claude': {'tier': 1, 'guard': True}}; tier counts from 1 as in the configurator. A provider that
    is not in the price list is an error (bad_ai) when a tier is chosen for it."""
    cat = catalog()['ai']
    items = []
    for prov in list(cat) + sorted(str(k) for k in (selection or {}) if k not in cat):
        s = (selection or {}).get(prov) or {}
        if not isinstance(s, dict):
            raise PriceError('bad_ai')
        t = s.get('tier') or 0
        if isinstance(t, bool) or not isinstance(t, (int, str)) or not str(t).isdigit():
            raise PriceError('bad_ai')
        i = int(t)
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


def percent_of(cents, pct):
    """pct percent of cents, half up."""
    return (cents * int(pct) + 50) // 100


def quote(model, chip, cpu, gpu, memory_gb, storage_gb, months, ai, discount=None, rent_pct=0, ai_pct=0):
    """Everything an order needs. discount: a callable (rent) -> cents off the machine rent (a discount code), or None.
    rent_pct / ai_pct: the customer's own discount in percent. The code and the customer's rent discount do not add up:
    whichever takes more off the rent applies (discount_source says which). ai_pct comes off the AI subscriptions."""
    machine = machine_monthly(model, chip, cpu, gpu, memory_gb, storage_gb)
    pct = half_up(Decimal(str(term_multiplier(months))) * 100)
    rent = (machine * months * pct + 50) // 100           # half up, integer arithmetic, same as the configurator
    items = ai_items(ai)
    aim = ai_monthly(items)
    code_cut = min(discount(rent), rent) if discount else 0
    user_cut = min(percent_of(rent, rent_pct), rent) if rent_pct else 0
    cut, source = (code_cut, 'code') if code_cut and code_cut >= user_cut else (user_cut, 'user') if user_cut else (0, None)
    ai_total = aim * months
    ai_cut = min(percent_of(ai_total, ai_pct), ai_total) if ai_pct else 0
    return {'machine_monthly': machine, 'months': months, 'full': machine * months, 'rent': rent, 'ai': items, 'ai_monthly': aim,
            'discount': cut, 'discount_source': source, 'ai_discount': ai_cut, 'total': rent - cut + ai_total - ai_cut}


def to_cny(cents, rate):
    """US cents -> fen at the given CNY per USD rate, half up."""
    return half_up(Decimal(cents) * Decimal(str(rate)))
