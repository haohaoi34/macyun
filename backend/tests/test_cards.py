"""Card shop: stock and holds, instant delivery, pre-orders filled oldest payment first, payment by balance and Alipay,
showing codes, refunds, replacing a card, limits, the back office."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import billing, cards, epay, mailer, store, tasks
from app.config import settings
from app.models import AuditLog, BalanceTxn, CardCode, CardOrder, CardProduct, CardSku, FinancialApproval, OutMail, User, now
from app.security import hash_password
from test_flow import admin_login, csrf, signup


def product(db, slug='steam-us', **sku):
    p = CardProduct(slug=slug, brand='Steam', name='Steam 钱包充值卡（美区）', name_en='Steam Wallet Card (US)',
                    region='仅限美国区账户', region_en='US accounts only', howto='登录\n兑换', howto_en='Sign in\nRedeem')
    db.add(p)
    db.flush()
    s = CardSku(product_id=p.id, label=sku.pop('label', '$10'), price=sku.pop('price', 1090), **sku)
    db.add(s)
    db.commit()
    return p, s


def stock(db, s, *codes, cost=980):
    out = cards.import_codes(db, s, '\n'.join(codes), cost, 'test', None)
    db.commit()
    return out


def fund(db, email, cents):
    u = db.execute(select(User).where(User.email == email)).scalar_one()
    billing.post(db, billing.lock(db, u.id), 'adjust', cents, note='test')
    db.commit()
    return u


def buy(client, s, qty=1, pay='balance', lang='en'):
    return client.post('/api/cards/orders', json={'sku_id': s.id, 'qty': qty, 'pay_method': pay, 'lang': lang})


def mails(db, kind):
    db.expire_all()
    return db.execute(select(OutMail).where(OutMail.kind == kind).order_by(OutMail.id)).scalars().all()


def order(db, no):
    db.expire_all()
    return db.execute(select(CardOrder).where(CardOrder.no == no)).scalar_one()


def test_catalog_shows_stock_state_and_language(client, db):
    p, s = product(db)
    db.add(CardSku(product_id=p.id, label='$50', price=5300, preorder=True))
    db.add(CardSku(product_id=p.id, label='$100', price=10500, preorder=False))
    db.commit()
    stock(db, s, 'AAAA-1111', 'AAAA-2222')
    r = client.get('/api/cards?lang=zh-Hans').json()['products']
    assert r == [{'slug': 'steam-us', 'category': 'other', 'brand': 'Steam', 'name': 'Steam 钱包充值卡（美区）', 'region': '仅限美国区账户', 'intro': '',
                  'from': 1090, 'to': r[0]['to'], 'state': 'in', 'featured': False, 'badge': None}]
    assert r[0]['to'] >= 1090
    d = client.get('/api/cards/products/steam-us?lang=ja').json()
    assert d['category'] == 'other'
    assert d['name'] == 'Steam Wallet Card (US)' and d['howto'] == ['Sign in', 'Redeem']
    assert [(k['label'], k['state'], k['left']) for k in d['skus']] == [('$10', 'in', 2), ('$50', 'pre', None), ('$100', 'out', None)]
    assert 'balance' in d['methods']
    assert client.get('/api/cards/products/nope').status_code == 404
    # nothing in the API ever carries a code
    assert 'AAAA' not in client.get('/api/cards/products/steam-us').text


def test_card_checkout_preserves_approved_price_and_replays_the_order(client, db):
    _, sku = product(db)
    signup(client, db)
    fund(db, 'buyer@example.com', 5000)
    spec = {'sku_id': sku.id, 'qty': 2, 'pay_method': 'balance'}
    approved = client.post('/api/cards/quote', json=spec).json()['total']
    sku.price += 100
    db.commit()
    headers = {'Idempotency-Key': 'card-checkout-1'}
    body = dict(spec, max_total=approved)
    changed = client.post('/api/cards/orders', headers=headers, json=body)
    assert changed.status_code == 409 and changed.json()['error'] == 'price_changed'
    assert not db.scalar(select(CardOrder.id))
    body['max_total'] = client.post('/api/cards/quote', json=spec).json()['total']
    created = client.post('/api/cards/orders', headers=headers, json=body)
    replay = client.post('/api/cards/orders', headers=headers, json=body)
    assert created.status_code == replay.status_code == 200
    assert created.json()['no'] == replay.json()['no']
    assert db.scalars(select(BalanceTxn.amount).where(BalanceTxn.kind == 'charge')).one() == -body['max_total']


def test_card_payment_and_refund_require_two_financial_operators(client, db, monkeypatch):
    _, sku = product(db)
    signup(client, db)
    order_no = buy(client, sku, pay='alipay').json()['no']
    path = '/admin/cards/orders/' + order_no
    admin_login(client, db)
    reviewer = User(email='finance@example.com', role='admin', admin_role='finance', password_hash=hash_password('finance123'))
    db.add(reviewer)
    db.commit()
    with TestClient(client.app) as other:
        other.post('/admin/login', data={'email': reviewer.email, 'password': 'finance123'})
        monkeypatch.setattr(settings, 'dev_mode', False)
        actions = [
            ({'action': 'mark_paid', 'remark': 'TEST-PAID-01'}, 'unpaid', 'preorder'),
            ({'action': 'refund', 'refund_to': 'balance', 'remark': 'requested'}, 'preorder', 'refunded'),
        ]
        for fields, initial, approved in actions:
            client.post(path, data=dict(fields, csrf=csrf(client, path)))
            assert order(db, order_no).status == initial
            assert '等待另一位财务操作人' in client.get(path).text
            page = other.get(path).text
            assert '核对凭证并批准' in page
            other.post(path, data=dict(fields, csrf=csrf(other, path)))
            assert order(db, order_no).status == approved
    approvals = db.scalars(select(FinancialApproval).where(FinancialApproval.target == order_no)).all()
    assert len(approvals) == 2 and all(a.approved_by == reviewer.id and a.approved_by != a.submitted_by for a in approvals)
    assert db.scalars(select(BalanceTxn.amount).where(BalanceTxn.kind == 'refund')).one() == sku.price


def test_catalog_returns_stored_categories(client, db):
    membership, _ = product(db, slug='monthly-membership')
    membership.category = 'membership'
    gift_card, _ = product(db, slug='gift-card')
    gift_card.category = 'gift_card'
    db.commit()

    products = client.get('/api/cards').json()['products']
    assert {row['slug']: row['category'] for row in products} == {
        'monthly-membership': 'membership',
        'gift-card': 'gift_card',
    }
    assert client.get('/api/cards/products/monthly-membership').json()['category'] == 'membership'


def test_codes_are_encrypted_and_deduplicated(client, db):
    _, s = product(db)
    batch, added, dupes, too_long, _ = stock(db, s, 'CODE-1', 'CODE-2', 'CODE-1', '  CODE-3  ', '', 'x' * 600)
    assert (added, dupes, too_long) == (3, 0, 1) and batch.count == 3
    rows = db.execute(select(CardCode)).scalars().all()
    assert all(not r.secret.startswith('CODE') and 'CODE' not in r.secret for r in rows)
    _, added, dupes, _, _ = stock(db, s, 'CODE-2', 'CODE-4')
    assert (added, dupes) == (1, 1)


def test_in_stock_purchase_is_delivered_at_once_and_codes_never_mailed(client, db):
    _, s = product(db)
    stock(db, s, 'STEAM-AAAA-0001', 'STEAM-AAAA-0002', 'STEAM-AAAA-0003')
    signup(client, db, lang='en')
    fund(db, 'buyer@example.com', 5000)
    r = buy(client, s, qty=2)
    assert r.status_code == 200 and r.json()['status'] == 'delivered' and r.json()['pay_url'] is None
    o = order(db, r.json()['no'])
    assert o.total == 2180 and o.cost == 1960 and o.delivered_at
    t = db.execute(select(BalanceTxn).where(BalanceTxn.card_order_id == o.id)).scalar_one()
    assert t.amount == -2180
    m = mails(db, 'card_delivered')
    assert len(m) == 1 and 'STEAM-AAAA' not in m[0].body + m[0].html and '/cards/order/?no=' + o.no in m[0].body
    # the order page shows no code until asked; asking records it
    j = client.get('/api/cards/orders/' + o.no).json()
    assert j['revealed'] is False and 'STEAM' not in str(j)
    codes = client.post('/api/cards/orders/%s/reveal' % o.no).json()['codes']
    assert codes == ['STEAM-AAAA-0001', 'STEAM-AAAA-0002']
    assert order(db, o.no).revealed_at is not None
    assert db.execute(select(AuditLog).where(AuditLog.action == 'card_reveal', AuditLog.target == o.no)).scalar_one()
    # someone else cannot see them
    client.post('/api/auth/logout')
    signup(client, db, email='other@example.com')
    assert client.post('/api/cards/orders/%s/reveal' % o.no).status_code == 404
    assert client.get('/api/cards/orders/' + o.no).status_code == 404


def test_preorders_are_filled_oldest_payment_first_and_whole(client, db):
    _, s = product(db, max_qty=5, ship_hours=48)
    signup(client, db, email='a@example.com')
    fund(db, 'a@example.com', 10000)
    a = buy(client, s, qty=2).json()
    client.post('/api/auth/logout')
    signup(client, db, email='b@example.com')
    fund(db, 'b@example.com', 10000)
    b = buy(client, s, qty=1).json()
    assert a['status'] == b['status'] == 'preorder'
    oa = order(db, a['no'])
    assert oa.deadline_at - oa.paid_at == timedelta(hours=48)
    assert len(mails(db, 'card_preorder')) == 2
    # one card: the first order needs two, so nobody gets anything yet (the second order does not jump the queue)
    assert stock(db, s, 'P-1')[4] == 0
    assert order(db, a['no']).status == 'preorder' and order(db, b['no']).status == 'preorder'
    # a new buyer cannot take the waiting card either: it is kept for the queue
    assert client.get('/api/cards/products/steam-us').json()['skus'][0]['state'] == 'pre'
    assert stock(db, s, 'P-2')[4] == 1
    assert order(db, a['no']).status == 'delivered' and order(db, b['no']).status == 'preorder'
    assert stock(db, s, 'P-3')[4] == 1
    assert order(db, b['no']).status == 'delivered'
    ready = mails(db, 'card_delivered')
    assert len(ready) == 2 and all('P-' not in m.body for m in ready)


def test_unpaid_order_holds_cards_then_lets_them_go(client, db):
    store.put(db, 'pay_alipay', '1')
    db.commit()
    _, s = product(db)
    stock(db, s, 'H-1')
    signup(client, db, email='slow@example.com')
    r = buy(client, s, pay='alipay').json()
    assert r['status'] == 'unpaid'
    c = cards.counts(db, [s.id])[s.id]
    assert c['held'] == 1 and cards.free(c) == 0
    # another buyer now sees a pre-order, not the held card
    assert client.get('/api/cards/products/steam-us').json()['skus'][0]['state'] == 'pre'
    o = order(db, r['no'])
    o.created_at = now() - timedelta(minutes=31)
    db.commit()
    assert tasks.maintenance()['cards_cancelled'] == 1
    assert order(db, r['no']).status == 'cancelled'
    assert cards.counts(db, [s.id])[s.id]['available'] == 1


def test_alipay_callback_pays_a_card_order_late_payment_becomes_preorder(client, db, epay_gateway):
    for k, v in (('pay_alipay', '1'), ('epay_gateway', 'https://pay.example.com/'), ('epay_pid', '1001'), ('epay_key', 'k'),
                 ('rate', '7.10')):
        store.put(db, k, v)
    db.commit()
    _, s = product(db)
    stock(db, s, 'ALI-1')
    signup(client, db)
    r = buy(client, s, pay='alipay').json()
    assert 'pay.example.com' in r['pay_url']
    o = order(db, r['no'])
    assert o.total_cny == 7739                     # 10.90 x 7.10
    # paid in time: the held card is delivered
    cb = {'pid': '1001', 'trade_no': 'T-1', 'out_trade_no': o.no, 'money': '77.39', 'trade_status': 'TRADE_SUCCESS'}
    cb['sign'] = epay.sign(cb, 'k')
    epay_gateway['trade_no'] = cb['trade_no']
    assert client.get('/api/pay/notify', params=cb, headers={'X-MB': ''}).text == 'success'
    assert order(db, o.no).status == 'delivered'
    back = client.get('/api/pay/return', params=dict(cb, l='en'), follow_redirects=False)
    assert back.headers['location'] == '/en/cards/order/?no=' + o.no
    # paid after the order was given up: honoured, and with the shelf empty it waits as a pre-order
    r2 = buy(client, s, pay='alipay').json()
    o2 = order(db, r2['no'])
    o2.created_at = now() - timedelta(minutes=40)
    db.commit()
    cards.cancel_stale(db)
    db.commit()
    cb2 = {'pid': '1001', 'trade_no': 'T-2', 'out_trade_no': o2.no, 'money': '77.39', 'trade_status': 'TRADE_SUCCESS'}
    cb2['sign'] = epay.sign(cb2, 'k')
    epay_gateway['trade_no'] = cb2['trade_no']
    assert client.get('/api/pay/notify', params=cb2, headers={'X-MB': ''}).text == 'success'
    assert order(db, o2.no).status == 'preorder'


def test_rules_for_buying(client, db):
    p, s = product(db, preorder=False, max_qty=3)
    signup(client, db)
    assert buy(client, s).json()['error'] == 'out_of_stock'
    stock(db, s, 'R-1', 'R-2', 'R-3', 'R-4')
    assert buy(client, s).json()['error'] == 'insufficient_funds'      # cards are never bought on the credit line
    u = fund(db, 'buyer@example.com', 1000)
    u.credit_limit = 100000
    db.commit()
    assert buy(client, s).json()['error'] == 'insufficient_funds'
    fund(db, 'buyer@example.com', 10000)
    assert buy(client, s, qty=4).json()['error'] == 'bad_quantity'
    p.daily_limit = 2000
    db.commit()
    assert buy(client, s, qty=2).json()['error'] == 'over_limit'
    assert buy(client, s, qty=1).status_code == 200
    assert buy(client, s, qty=1).json()['error'] == 'over_limit'
    p.active = False
    db.commit()
    assert buy(client, s).status_code == 404
    client.post('/api/auth/logout')
    assert buy(client, s).status_code == 401


def test_refund_puts_unseen_cards_back_and_voids_seen_ones(client, db):
    _, s = product(db, preorder=True)
    stock(db, s, 'F-1', 'F-2', 'F-3')
    signup(client, db)
    fund(db, 'buyer@example.com', 10000)
    unseen = buy(client, s).json()['no']
    seen = buy(client, s).json()['no']
    client.post('/api/cards/orders/%s/reveal' % seen)
    admin = User(email='staff@example.com', password_hash='x')
    db.add(admin)
    db.commit()
    amount, back = cards.refund(db, order(db, unseen), admin, True)
    db.commit()
    assert (amount, back) == (1090, 1)
    amount, back = cards.refund(db, order(db, seen), admin, True)
    db.commit()
    assert back == 0
    c = cards.counts(db, [s.id])[s.id]
    assert c['available'] == 2 and c['void'] == 1
    u = db.execute(select(User).where(User.email == 'buyer@example.com')).scalar_one()
    assert u.balance == 10000
    assert len(mails(db, 'card_refund')) == 2
    with pytest.raises(cards.CardError):
        cards.refund(db, order(db, seen), admin, True)


def test_replace_a_card(client, db):
    _, s = product(db)
    stock(db, s, 'X-1', 'X-2')
    signup(client, db)
    fund(db, 'buyer@example.com', 5000)
    no = buy(client, s).json()['no']
    o = order(db, no)
    old = o.codes[0]
    new = cards.replace(db, o, old.id, '客户说无效')
    db.commit()
    assert client.post('/api/cards/orders/%s/reveal' % no).json()['codes'] == ['X-2']
    db.refresh(old)
    assert old.status == 'void' and new.status == 'sold'
    assert mails(db, 'card_replaced')
    with pytest.raises(cards.CardError) as e:
        cards.replace(db, order(db, no), new.id, 'again')
    assert e.value.code == 'no_stock'


def test_back_office_card_pages(client, db):
    admin_login(client, db)
    t = csrf(client, '/admin/cards/new')
    r = client.post('/admin/cards/new', data={'csrf': t, 'slug': 'apple-us', 'brand': 'Apple', 'name': 'Apple 礼品卡（美区）',
                                              'name_en': 'Apple Gift Card (US)', 'pm_balance': '1', 'pm_usdt': '1', 'daily_limit': '200',
                                              'active': '1'}, follow_redirects=False)
    p = db.execute(select(CardProduct)).scalar_one()
    assert r.headers['location'].startswith('/admin/cards/%d' % p.id)
    assert p.pay_methods == 'balance,usdt' and p.daily_limit == 20000
    client.post('/admin/cards/%d' % p.id, data={'csrf': t, 'action': 'sku_add', 'label': '$25', 'price': '26', 'max_qty': '10',
                                               'low_stock': '2', 'ship_hours': '24', 'sort': '0', 'preorder': '1', 'active': '1'})
    s = db.execute(select(CardSku)).scalar_one()
    assert (s.price, s.ship_hours, s.preorder) == (2600, 24, True)
    # a customer pre-orders, then the import fills it
    client.post('/admin/logout', data={'csrf': t})
    signup(client, db)
    fund(db, 'buyer@example.com', 5000)
    no = buy(client, s).json()['no']
    assert order(db, no).status == 'preorder'
    client.post('/api/auth/logout')
    r = client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1'}, follow_redirects=False)
    t = csrf(client, '/admin/cards/stock')
    r = client.post('/admin/cards/stock', data={'csrf': t, 'sku_id': s.id, 'codes': 'APL-1\nAPL-2\nAPL-1', 'cost': '24.5'}, follow_redirects=False)
    assert '1' in r.headers['location']
    assert order(db, no).status == 'delivered' and order(db, no).cost == 2450
    for path in ('/admin/cards', '/admin/cards/%d' % p.id, '/admin/cards/stock', '/admin/cards/orders', '/admin/cards/orders?status=delivered&q=buyer',
                 '/admin/cards/orders/' + no):
        page = client.get(path)
        assert page.status_code == 200, path
        assert 'APL-' not in page.text, path            # codes stay hidden until someone asks
    shown = client.post('/admin/cards/orders/' + no, data={'csrf': t, 'action': 'reveal'})
    assert 'APL-1' in shown.text
    assert db.execute(select(AuditLog).where(AuditLog.action == 'card_reveal_admin')).scalar_one()
    client.post('/admin/cards/orders/' + no, data={'csrf': t, 'action': 'refund', 'refund_to': 'balance', 'remark': 'test'})
    assert order(db, no).status == 'refunded'
    b = db.execute(select(CardCode.batch_id)).scalars().first()
    client.post('/admin/cards/batches/%d/void' % b, data={'csrf': t, 'reason': '供应商召回'})
    assert cards.counts(db, [s.id])[s.id]['available'] == 0


def test_every_card_email_renders_in_every_language(client, db):
    from app import mail_samples
    from app.mail_texts import T
    for lang in T:
        for sid in ('card_preorder', 'card_sent', 'card_ready', 'card_replaced', 'card_refund_balance', 'card_refund_original'):
            subject, text, html = mail_samples.render(lang, sid)
            assert '{' not in subject + text and html, (lang, sid)
    assert mailer.T['ja']['card_sent_subject'].startswith('【macyun】')
