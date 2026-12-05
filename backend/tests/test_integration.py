"""The Mac business and the shop for memberships and cards working as one: money figures, the to-do list, search,
receipts, reports and customer pages count both; what the shop shows first (featured products, labels, option names in
every language); enrolling a Mac and learning its public address from the agent."""
import csv
import io

from sqlalchemy import select

from app import cards, console, discounts, fleet, optlabel, receipts, revenue
from app.models import AuditLog, CardOrder, CardProduct, CardSku, DiscountCode, Invoice, Machine, Order, User
from test_cards import buy, fund, mails, order, product, stock
from test_fleet import enrol_key, register, token_of, beat
from test_flow import M4, admin_login, csrf, signup
from test_guest import mac


def paid_card(client, db, codes=('C-1',), qty=1):
    """A signed-in customer buys a card in stock with their balance. Returns (order no, sku)."""
    _, s = product(db)
    stock(db, s, *codes)
    signup(client, db)
    fund(db, 'buyer@example.com', 10000)
    r = buy(client, s, qty=qty)
    assert r.status_code == 200, r.text
    return r.json()['no'], s


# ---------- the back office counts card sales with everything else ----------

def test_card_sales_count_in_revenue_dashboard_and_refunds_take_them_out(client, db):
    no, _ = paid_card(client, db)
    t = revenue.totals(db)
    assert t['month']['cards'] == 1090 and t['month']['card_orders'] == 1
    assert t['month']['total'] == 1090 and t['month']['rent'] == 0 and t['today']['orders'] == 1
    assert revenue.monthly(db)[-1]['cards'] == 1090 and revenue.monthly(db)[-1]['total'] == 1090
    assert console.daily(db, 2)[-1] == {'d': console.daily(db, 2)[-1]['d'], 'usd': 1090, 'n': 1}
    assert console.kpis(db, [])['month_cards'] == 1090
    # refunded: the money is no longer revenue
    cards.refund(db, order(db, no), None, True, note='test')
    db.commit()
    assert revenue.totals(db)['month']['cards'] == 0 and revenue.monthly(db)[-1]['total'] == 0


def test_card_order_gets_a_receipt_and_shows_in_search_and_timeline(client, db):
    no, _ = paid_card(client, db)
    inv = db.execute(select(Invoice)).scalar_one()
    assert inv.kind == 'card' and inv.card_order.no == no and inv.amount == 1090
    got = client.get('/api/invoices').json()['invoices']
    assert [i['card_order_no'] for i in got] == [no]
    page = client.get('/api/invoices/' + got[0]['no'])
    assert page.status_code == 200 and 'Steam Wallet Card (US) $10 × 1' in page.text      # the buyer signed up in German
    assert receipts.issue_card(db, order(db, no)).id == inv.id                            # once per order
    hits = console.search(db, no)
    assert [h['kind'] for h in hits] == ['点卡订单']
    u = db.execute(select(User).where(User.email == 'buyer@example.com')).scalar_one()
    financial_events = console.user_timeline(db, u, financial=True, audit=False)
    assert any(e['kind'] == 'pay' and e['href'] == '/admin/cards/orders/' + no for e in financial_events)
    support_events = console.user_timeline(db, u, financial=False, audit=False)
    assert all(no not in e['text'] for e in support_events)


def test_waiting_preorders_are_on_the_to_do_list(client, db):
    _, s = product(db)                                                   # nothing in stock, pre-orders allowed
    signup(client, db)
    fund(db, 'buyer@example.com', 5000)
    no = buy(client, s).json()['no']
    assert order(db, no).status == 'preorder'
    line = [x for x in console.todo(db) if x['kind'] == 'cards']
    assert len(line) == 1 and '/admin/cards/stock?sku=%d' % s.id in line[0]['href']
    stock(db, s, 'LATE-1')                                               # stock arrives: the pre-order is filled
    assert order(db, no).status == 'delivered' and not [x for x in console.todo(db) if x['kind'] == 'cards']


def test_customer_pages_and_reports_include_card_orders(client, db):
    no, _ = paid_card(client, db)
    assert client.get('/api/overview').status_code == 200
    client.post('/api/auth/logout')
    admin_login(client, db)
    u = db.execute(select(User).where(User.email == 'buyer@example.com')).scalar_one()
    users = client.get('/admin/users').text
    assert 'buyer@example.com' in users and '$10.90' in users                   # spent: Mac rent and cards together
    assert no in client.get('/admin/users/%d' % u.id).text
    rows = list(csv.reader(io.StringIO(client.get('/admin/reports/cards.csv').text.lstrip('﻿'))))
    assert rows[0][0] and any(no in r for r in rows[1:])
    monthly = list(csv.DictReader(io.StringIO(client.get('/admin/reports/monthly.csv').text.lstrip('﻿'))))
    assert any(r.get('cards_usd') == '10.90' for r in monthly)
    pay = client.get('/admin/reports/payments.csv').text
    assert no not in pay                    # paid from the balance: money already received when it was topped up
    for path in ('/admin/', '/admin/screen', '/admin/screen?scene=business'):
        assert client.get(path).status_code == 200, path


def test_a_typed_address_with_unpaid_guest_orders_does_not_use_up_a_members_code(client, db):
    """Someone types a member's email at checkout with a once-per-customer code and never pays: the member can still
    use the code. Orders placed without signing in still count among themselves."""
    signup(client, db, email='member@example.com', lang='en')
    db.add(DiscountCode(code='ONCE', kind='percent', value=10, per_user=1))
    db.commit()
    client.post('/api/auth/logout')
    r = mac(client, email='member@example.com', code='ONCE')
    assert r.status_code == 200, r.text
    u = db.execute(select(User).where(User.email == 'member@example.com')).scalar_one()
    assert discounts.find(db, 'ONCE', user_id=u.id, model='Mac mini', months=1, kind='new').code == 'ONCE'
    try:
        discounts.find(db, 'ONCE', user_id=u.id, model='Mac mini', months=1, kind='new', as_guest=True)
        raise AssertionError('a second guest order should not get the code again')
    except discounts.DiscountError as e:
        assert e.code == 'already_used'


# ---------- what the shop shows first ----------

def claude(db, slug='claude-pro', featured=True, badge='hot', sort=0):
    p = CardProduct(slug=slug, brand='Claude', name='Claude Pro', name_en='Claude Pro', region='个人会员', region_en='Individual plan',
                    featured=featured, badge=badge, sort=sort)
    db.add(p)
    db.flush()
    s = CardSku(product_id=p.id, label='1 个月', price=2200)
    db.add(s)
    db.commit()
    return p, s


def test_featured_products_come_first_and_the_home_page_gets_only_them(client, db):
    product(db)                                                          # a gift card, not featured
    claude(db)
    claude(db, slug='claude-max', badge='bogus', sort=5)
    r = client.get('/api/cards?lang=en').json()['products']
    assert [p['slug'] for p in r] == ['claude-pro', 'claude-max', 'steam-us']
    assert [(p['featured'], p['badge']) for p in r] == [(True, 'hot'), (True, None), (False, None)]
    home = client.get('/api/cards?lang=en&featured=1').json()['products']
    assert [p['slug'] for p in home] == ['claude-pro', 'claude-max']


def test_option_names_in_every_language(client, db):
    _, s = claude(db)
    want = {'zh-CN': '1 个月', 'zh-TW': '1 個月', 'en': '1 month', 'ja': '1 か月', 'ko': '1개월', 'es': '1 mes', 'pt': '1 mês',
            'fr': '1 mois', 'de': '1 Monat', 'ru': '1 месяц'}
    for lang, text in want.items():
        d = client.get('/api/cards/products/claude-pro?lang=' + lang).json()
        assert d['skus'][0]['label'] == text, lang
    assert [optlabel.label('%d 个月' % n, None, 'ru') for n in (2, 5, 11, 21)] == ['2 месяца', '5 месяцев', '11 месяцев', '21 месяц']
    assert optlabel.label('$10', None, 'ja') == '$10' and optlabel.label('标准版', 'Standard', 'fr') == 'Standard'
    # the order keeps the names it was bought with, and the email says them in the buyer's language
    stock(db, s, 'CL-1')
    signup(client, db, lang='ru')
    fund(db, 'buyer@example.com', 5000)
    no = buy(client, s, lang='ru').json()['no']
    assert order(db, no).sku_label == '1 个月'
    m = mails(db, 'card_delivered')[-1]
    assert 'Claude Pro 1 месяц × 1' in m.body and 'CL-1' not in m.body


def test_back_office_marks_a_product_featured_with_a_label_and_an_english_option_name(client, db):
    admin_login(client, db)
    t = csrf(client, '/admin/cards/new')
    page = client.get('/admin/cards/new').text
    assert '首页主推' in page and '角标' in page
    client.post('/admin/cards/new', data={'csrf': t, 'slug': 'claude-team', 'brand': 'Claude', 'name': 'Claude Team',
                                          'name_en': 'Claude Team', 'featured': '1', 'badge': 'new', 'active': '1'})
    p = db.execute(select(CardProduct)).scalar_one()
    assert p.featured and p.badge == 'new'
    client.post('/admin/cards/%d' % p.id, data={'csrf': t, 'action': 'sku_add', 'label': '标准版', 'label_en': 'Standard', 'price': '30',
                                               'max_qty': '5', 'low_stock': '2', 'ship_hours': '24', 'sort': '0', 'active': '1'})
    s = db.execute(select(CardSku)).scalar_one()
    assert (s.label, s.label_en) == ('标准版', 'Standard')
    assert '规格' in client.get('/admin/cards/%d' % p.id).text and '面值' not in client.get('/admin/cards').text


# ---------- adding a Mac with one command ----------

def test_public_address_is_learned_unless_typed_or_rented(db):
    m = Machine(label='A', status='available', **M4)
    db.add(m)
    db.flush()
    fleet.learn_ip(db, m, '192.168.1.20')                     # a private address is not what customers connect to
    assert m.ip is None
    fleet.learn_ip(db, m, '45.118.132.27')
    assert (m.ip, m.ip_auto) == ('45.118.132.27', True)
    fleet.learn_ip(db, m, '45.118.132.28')                     # the line changed: follow it, and say so in the log
    assert m.ip == '45.118.132.28'
    db.flush()
    assert db.execute(select(AuditLog).where(AuditLog.action == 'agent_ip')).scalar_one().detail == '45.118.132.27 -> 45.118.132.28'
    m.ip, m.ip_auto = '203.0.113.9', False                    # typed in the back office
    fleet.learn_ip(db, m, '45.118.132.27')
    assert m.ip == '203.0.113.9'
    m.ip_auto, m.status = True, 'rented'                       # a customer's VPN must not move the address
    fleet.learn_ip(db, m, '45.118.132.30')
    assert m.ip == '203.0.113.9'


def test_registration_names_and_addresses_the_mac_itself(client, db):
    enrol_key(db)
    hdr = {'X-Forwarded-For': '45.118.132.27'}
    r = client.post('/api/agent/register', data=_reg('C02TEST0001'), headers=dict(hdr, **{'X-MB': ''}))
    assert r.status_code == 200, r.text
    r2 = client.post('/api/agent/register', data=_reg('C02TEST0002'), headers=dict(hdr, **{'X-MB': ''}))
    assert r2.status_code == 200, r2.text
    ms = db.execute(select(Machine).order_by(Machine.id)).scalars().all()
    assert [m.label for m in ms] == ['Mac mini', 'Mac mini 0002']        # fresh Macs share a name: the serial tells them apart
    assert all(m.ip == '45.118.132.27' and m.ip_auto for m in ms)
    # the heartbeat keeps following the public address while the Mac is not rented
    r3 = client.post('/api/agent/heartbeat', data={'v': fleet.agent_script()[1]},
                     headers={'Authorization': 'Bearer ' + token_of(r), 'X-MB': '', 'X-Forwarded-For': '45.118.132.40'})
    assert r3.status_code == 200
    db.expire_all()
    assert db.get(Machine, ms[0].id).ip == '45.118.132.40'


def _reg(serial):
    from test_fleet import GPU, HW
    return dict(key='mk_test-enrolment-key', serial=serial, hw=HW.replace('C02TEST0001', serial), gpu_cores=GPU,
                disk_bytes='251000193024', mem_bytes=str(16 << 30), hostname='Mac mini', os='26.5 (25F71)', v=fleet.agent_script()[1])


def test_add_machine_page_leads_with_agent_enrollment(client, db):
    admin_login(client, db)
    page = client.get('/admin/machines/new')
    assert page.status_code == 200
    assert page.text.index('生成登记密钥') < page.text.index('手动添加一台不装代理的机器')
    assert 'action="/admin/machines/enrol"' in page.text
    t = csrf(client, '/admin/machines/new')
    r = client.post('/admin/machines/enrol', data={'csrf': t, 'key_hours': '24'}, follow_redirects=True)
    assert '已生成安装命令' in r.text
    db.expire_all()
    key = fleet.enroll_key(db)
    assert key.startswith('mk_') and key in r.text and 'data-copy="#enrol-cmd"' in r.text
    assert 'install.sh' not in r.text
    r = client.post('/admin/machines/enrol', data={'csrf': t, 'action': 'expire'}, follow_redirects=True)
    assert '安装命令已作废' in r.text
    db.expire_all()
    assert not fleet.enroll_key(db)
    # a Mac added by hand: a typed address stays, an empty one goes back to the agent
    m = Machine(label='B', status='available', agent_token='x', agent_ip='45.118.132.50', ip='45.118.132.50', ip_auto=True, **M4)
    db.add(m)
    db.commit()
    base = {'csrf': t, 'label': 'B', 'status': 'available', 'ssh_user': 'mac', 'spec': 'Mac mini|M4|10|10|16|256'}
    client.post('/admin/machines/%d' % m.id, data=dict(base, ip='203.0.113.77'))
    db.expire_all()
    assert (db.get(Machine, m.id).ip, db.get(Machine, m.id).ip_auto) == ('203.0.113.77', False)
    client.post('/admin/machines/%d' % m.id, data=dict(base, ip=''))
    db.expire_all()
    assert (db.get(Machine, m.id).ip, db.get(Machine, m.id).ip_auto) == ('45.118.132.50', True)
