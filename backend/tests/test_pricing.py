"""The server charges exactly what the configurator shows: same catalogue, same arithmetic (checked by running the
real configurator script in Node for every configuration and term)."""
import json
import os
import re
import subprocess
import sys

import pytest

from app import pricing

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'tools')
sys.path.insert(0, TOOLS)


def test_catalog_matches_site_data():
    from sitepkg import prices as site_prices
    assert pricing.catalog() == json.loads(json.dumps(site_prices.script_data()))


def _js_totals(cases):
    from sitepkg import l10n, prices as site_prices
    script = open(os.path.join(TOOLS, 'order_script.js'), encoding='utf-8').read()
    script = script.replace('/*PRICES*/null', json.dumps(site_prices.script_data()))
    script = re.sub(r'/\*PRE:([\w,]+)\*/', lambda match: l10n._preamble('en', match.group(1)), script)
    js = ('class DCLogic { constructor() { this.props = {}; } setState(o) { this.state = Object.assign({}, this.state, o); } }\n'
          + script + '\nconst cases = ' + json.dumps(cases) + ';\n'
          'console.log(JSON.stringify(cases.map((c) => { const x = new Component(); x.props = { start: c.start };'
          ' x.state = Object.assign({}, x.state, c.state); const v = x.renderVals(); return [v.sum.total, v.sum.monthly]; })));')
    out = subprocess.run(['node', '-'], input=js, capture_output=True, encoding='utf-8', check=True).stdout
    return json.loads(out)


def _cents(s):
    s = s.replace('$', '').replace(',', '')
    whole, _, frac = s.partition('.')
    return int(whole) * 100 + int((frac + '00')[:2])


def test_server_totals_equal_configurator_totals():
    cat = pricing.catalog()
    terms = [t[0] for t in cat['terms']]
    cases, expect = [], []
    sold = set(cat['ai'])
    # the last two hold providers we do not sell (a choice saved in an old browser): the configurator leaves them out
    ai_sets = [({}, {}), ({'claude': 1}, {'claude': True}), ({'claude': 3}, {}), ({'claude': 2}, {'claude': True}),
               ({'gpt': 1, 'claude': 2}, {'gpt': True}), ({'gpt': 3, 'gemini': 2}, {'gemini': True})]
    n = 0
    for pi, m in enumerate(cat['mac']):
        for ci, c in enumerate(m['chips']):
            for vi, v in enumerate(c['variants']):
                for mi, mem in enumerate(c['memory']):
                    if len(mem) > 2 and vi not in mem[2]:
                        continue
                    for si, ssd in enumerate(c['storage']):
                        for ti, months in enumerate(terms):
                            ai_pick, guard = ai_sets[n % len(ai_sets)]
                            n += 1
                            cases.append({'start': m['model'], 'state': {'prod': pi, 'chip': ci, 'variant': vi, 'mem': mi, 'ssd': si,
                                                                         'term': ti, 'ai': ai_pick, 'guard': guard}})
                            sel = {k: {'tier': t, 'guard': guard.get(k, False)} for k, t in ai_pick.items() if k in sold}
                            q = pricing.quote(m['model'], c['chip'], v[0], v[1], mem[0], ssd[0], months, sel)
                            expect.append((q['total'], q['machine_monthly'] + q['ai_monthly']))
    got = _js_totals(cases)
    assert len(got) == len(expect) > 300
    bad = [(cases[i], got[i], expect[i]) for i in range(len(got)) if (_cents(got[i][0]), _cents(got[i][1])) != expect[i]]
    assert not bad, bad[:3]


def test_known_prices():
    q = pricing.quote('Mac mini', 'M4', 10, 10, 16, 256, 1, {})
    assert q['total'] == 9990
    q = pricing.quote('Mac mini', 'M4', 10, 10, 16, 256, 3, {})
    assert q['rent'] == (9990 * 3 * 95 + 50) // 100 == 28472
    q = pricing.quote('Mac mini', 'M4', 10, 10, 16, 256, 1, {'claude': {'tier': 1, 'guard': True}})
    assert q['ai_monthly'] == 3000 + 1000          # Claude Pro $20 x1.5, plus ban protection $20 x0.5
    q = pricing.quote('Mac mini', 'M4', 10, 10, 16, 256, 1, {'claude': {'tier': 2}}, discount=lambda rent: rent // 2)
    assert q['discount'] == 4995 and q['total'] == 4995 + 15000   # the discount never touches AI (Claude Max $100 x1.5)


def test_only_claude_is_sold():
    assert list(pricing.catalog()['ai']) == ['claude']
    for prov in ('gpt', 'gemini'):
        with pytest.raises(pricing.PriceError):
            pricing.quote('Mac mini', 'M4', 10, 10, 16, 256, 1, {prov: {'tier': 1}})


def test_bad_configurations_are_rejected():
    with pytest.raises(pricing.PriceError):
        pricing.quote('Mac mini', 'M4', 10, 10, 64, 256, 1, {})
    with pytest.raises(pricing.PriceError):
        pricing.quote('Mac Studio', 'M5 Max', 18, 32, 128, 512, 1, {})   # 128GB needs the 40-core GPU
    with pytest.raises(pricing.PriceError):
        pricing.quote('Mac mini', 'M4', 10, 10, 16, 256, 2, {})
    with pytest.raises(pricing.PriceError):
        pricing.quote('Mac mini', 'M4', 10, 10, 16, 256, 1, {'claude': {'tier': 9}})


def test_cny_conversion_half_up():
    assert pricing.to_cny(9990, '7.20') == 71928
    assert pricing.to_cny(1, '7.25') == 7          # 7.25 fen -> 7
    assert pricing.to_cny(3, '7.25') == 22         # 21.75 -> 22
