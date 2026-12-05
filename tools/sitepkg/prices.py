# Prices of the site, read from tools/prices.json (US dollars). Machines rent per month for Apple's US price / divisor.
import json, os
_P = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'prices.json'), encoding='utf-8'))
DIV = _P['divisor']
MULT = _P.get('option_multiplier', {'memory': 1, 'storage': 1})   # memory and storage upgrades only


def cents(apple_usd):
    """Monthly rent in US cents for an Apple US price."""
    return round(apple_usd * 100 / DIV)


def script_data():
    """The catalogue in US cents per month, for the configurator script."""
    mac = []
    for m in _P['mac']:
        chips = []
        for c in m['chips']:
            apple_base = cents(c['variants'][0][2])
            base = int(round(c['monthly'] * 100)) if 'monthly' in c else apple_base   # the base rent can be set by hand
            chips.append({'chip': c['chip'], 'base': base,
                          'variants': [[v[0], v[1], cents(v[2]) - apple_base] for v in c['variants']],
                          'memory': [[x[0], cents(x[1]) * MULT['memory']] + ([x[2]] if len(x) > 2 else []) for x in c['memory']],
                          'storage': [[x[0], cents(x[1]) * MULT['storage']] for x in c['storage']]})
        mac.append({'model': m['model'], 'first': m['first'], 'chips': chips})
    ai = {k: [ai_tier(t, k) for t in v] for k, v in _P['ai'].items()}
    return {'mac': mac, 'ai': ai, 'terms': _P['terms']}


def ai_providers():
    """The AI subscriptions sold with a machine, in the order of tools/prices.json ('ai')."""
    return list(_P['ai'])


def _times(c, factor):
    """c US cents times factor, rounded half up to the cent (19.99 x 1.5 = 29.99)."""
    from decimal import Decimal, ROUND_HALF_UP
    return int((Decimal(c) * Decimal(str(factor))).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def ai_tier(t, provider):
    """[brand, tier, official monthly USD, show the price in the tier name?] -> prices in US cents per month."""
    official = int(round(t[2] * 100))
    return {'brand': t[0], 'name': t[1], 'split': len(t) > 3, 'official': official,
            'price': _times(official, _P['ai_markup'][provider]), 'guard': _times(official, _P['ai_guarantee_extra'])}


def _model(name):
    return next(m for m in script_data()['mac'] if m['model'] == name)


def chip_from(model, chip):
    return next(c['base'] for c in _model(model)['chips'] if c['chip'] == chip)


def model_from(model):
    return min(c['base'] for c in _model(model)['chips'])


def model_max(model):
    """Monthly rent of the most expensive configuration of a model."""
    best = 0
    for c in _model(model)['chips']:
        for i, v in enumerate(c['variants']):
            mem = max(x[1] for x in c['memory'] if len(x) < 3 or i in x[2])
            best = max(best, c['base'] + v[2] + mem + max(x[1] for x in c['storage']))
    return best


def model_count(model):
    return len(_model(model)['chips'])


def hosting(kind):
    return round(_P['hosting'][kind] * 100)


def term_total(model, chip, months):
    """Sample order amounts: the base configuration of a chip for a term, in cents."""
    off = dict((t[0], t[1]) for t in _P['terms'])[months]
    return round(chip_from(model, chip) * months * off)


def src(c):
    """A price as written in the Chinese page source: $79.90, $29. l10n formats it for each language."""
    return '$%d' % (c // 100) if c % 100 == 0 else '$%d.%02d' % (c // 100, c % 100)


CURRENCY = _P['currency']
