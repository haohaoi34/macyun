"""Buying without an account: Mac and card orders with only an email, following them with the order token, signing up
with that address to find them in the account, and what must stay invisible to whoever typed the address."""
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select

from app import cards, epay, fulfill, guest, payments, store
from app.models import AuditLog, CardOrder, Device, Order, OutMail, User, now
from test_cards import mails, product, stock
from test_flow import M4, add_machine, admin_login, csrf, last_code, signup

MAC = dict(M4, months=1, pay_method='alipay', lang='en', contact='tg:@buyer', note='')


def mac(client, email='guest@example.com', **kw):
    return client.post('/api/guest/orders', json=dict(MAC, email=email, **kw))


def cardbuy(client, s, email='guest@example.com', qty=1, pay='alipay', lang='en'):
    return client.post('/api/guest/cards', json={'sku_id': s.id, 'qty': qty, 'pay_method': pay, 'lang': lang, 'email': email, 'contact': 'wx:abc'})


def tok(no):
    return {'X-Order-Token': guest.token(no)}


def user(db, email):
    db.expire_all()
    return db.execute(select(User).where(User.email == email)).scalar_one_or_none()


def register(client, db, email, lang='en'):
    assert client.post('/api/auth/code', json={'email': email, 'purpose': 'register', 'lang': lang}).status_code == 200
    code, _ = last_code(db, email)
    r = client.post('/api/auth/register', json={'email': email, 'code': code, 'password': 'goodpass123', 'lang': lang})
    assert r.status_code == 200, r.text
    return r.json()


def test_guest_mac_order_paid_delivered_then_claimed_by_sign_up(client, db):
    add_machine(db)
    r = mac(client)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j['token'] == guest.token(j['no']) and j['status'] == 'unpaid'
    u = user(db, 'guest@example.com')
    assert u.status == 'guest' and u.password_hash == '' and u.contact == 'tg:@buyer'
    # the browser that placed it follows it with the token; without it there is nothing to see
    assert client.get('/api/guest/orders/' + j['no']).status_code == 404
    assert client.get('/api/guest/orders/' + j['no'], headers={'X-Order-Token': '0' * 32}).status_code == 404
    st = client.get('/api/guest/orders/' + j['no'], headers=tok(j['no'])).json()
    assert st['status'] == 'unpaid' and st['kind'] == 'mac' and st['email_masked'] == 'g***@example.com' and 'pay_before' in st
    assert client.post('/api/guest/orders/%s/dev-pay' % j['no'], headers=tok(j['no'])).json()['status'] == 'delivered'
    st = client.get('/api/guest/orders/' + j['no'], headers=tok(j['no'])).text
    assert 'ssh' not in st.lower() and 'uu' not in st.lower()          # never the login details
    # the email tells the address to sign up, not to sign in
    m = mails(db, 'delivered')[-1]
    assert m.to == 'guest@example.com' and '/en/register/' in m.body and 'isn’t registered' in m.body
    assert 'Sign up with this email' in m.html and 'because someone entered this address' in m.body
    # a guest account cannot sign in
    assert client.post('/api/auth/login', json={'email': 'guest@example.com', 'password': ''}).status_code == 401
    # signing up with the address takes the account over, with the Mac in it
    me = register(client, db, 'guest@example.com')
    assert me['claimed'] == {'orders': 1, 'cards': 0}
    u = user(db, 'guest@example.com')
    assert u.status == 'active' and u.claimed_at is not None
    assert [o['no'] for o in client.get('/api/orders').json()['orders']] == [j['no']]
    devs = client.get('/api/devices').json()['devices']
    assert devs[0]['access']['ssh_password'] == 'ssh-secret'
    assert db.execute(select(AuditLog).where(AuditLog.action == 'guest_claimed')).scalar_one()
    # emails from now on are the normal ones: no sign-up note
    assert not [x for x in mails(db, 'welcome') if '/register/' in x.body]


def test_guest_checkout_refuses_what_it_must(client, db):
    assert mac(client, pay_method='balance').json()['error'] == 'bad_pay_method'
    assert mac(client, email='not-an-email').json()['error'] == 'bad_email'
    db.add(User(email='boss@minibay.test', password_hash='x', role='admin'))
    db.add(User(email='banned@example.com', password_hash='x', status='disabled'))
    db.commit()
    assert mac(client, email='boss@minibay.test').json()['error'] == 'email_unavailable'
    assert mac(client, email='banned@example.com').json()['error'] == 'email_unavailable'
    for _ in range(guest.MAX_UNPAID):
        assert mac(client, email='many@example.com').status_code == 200
    assert mac(client, email='many@example.com').json()['error'] == 'too_many_unpaid'
    # signed in: the normal checkout, not this one
    signup(client, db, email='member@example.com')
    assert mac(client, email='member@example.com').json()['error'] == 'signed_in'


def test_rate_limit_per_address(client, db):
    for _ in range(6):                               # each one given up, so the unpaid limit is not what stops it
        no = mac(client, email='flood@example.com').json()['no']
        client.post('/api/guest/orders/%s/cancel' % no, headers=tok(no))
    r = mac(client, email='flood@example.com')
    assert r.status_code == 429 and r.json()['error'] == 'too_many'
    assert mac(client, email='other@example.com').status_code == 200


def test_unpaid_guest_order_with_someone_elses_address_stays_invisible(client, db):
    """Anybody can type a member's address: the unpaid order is not shown to the member, sends no email, does not use up
    their unpaid-order allowance, and their personal discount is not applied."""
    signup(client, db, email='member@example.com', lang='en')
    u = user(db, 'member@example.com')
    u.rent_discount_pct = 30
    db.commit()
    client.post('/api/auth/logout')
    before = len(db.execute(select(OutMail).where(OutMail.to == 'member@example.com')).scalars().all())
    no = mac(client, email='member@example.com').json()['no']
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert o.user_id == u.id and o.guest and o.discount == 0 and o.discount_source is None
    # reminder and cancellation: nothing is mailed
    o.created_at = now() - timedelta(minutes=40)
    db.commit()
    fulfill.remind_unpaid(db)
    fulfill.cancel_stale(db)
    db.commit()
    db.expire_all()
    assert len(db.execute(select(OutMail).where(OutMail.to == 'member@example.com')).scalars().all()) == before
    # placed again and still unpaid: the member does not see it anywhere
    no2 = mac(client, email='member@example.com').json()['no']
    client.post('/api/auth/login', json={'email': 'member@example.com', 'password': 'goodpass123'})
    assert client.get('/api/orders').json()['orders'] == []
    assert client.get('/api/orders/' + no2).status_code == 404
    # paid: it is the member's now, with a line saying why
    client.post('/api/auth/logout')
    add_machine(db)
    client.post('/api/guest/orders/%s/dev-pay' % no2, headers=tok(no2))
    client.post('/api/auth/login', json={'email': 'member@example.com', 'password': 'goodpass123'})
    assert [x['no'] for x in client.get('/api/orders').json()['orders']] == [no2]
    m = mails(db, 'delivered')[-1]
    assert 'without signing in' in m.body and '/register/' not in m.body


def test_guest_card_order_holds_nothing_and_is_delivered_at_payment(client, db):
    p, s = product(db)
    p.new_user_limit = 5000
    db.commit()
    stock(db, s, 'G-1', 'G-2')
    j = cardbuy(client, s).json()
    o = db.execute(select(CardOrder).where(CardOrder.no == j['no'])).scalar_one()
    assert o.guest and o.contact == 'wx:abc' and o.user.status == 'guest'
    # nothing held: the shelf still shows both cards
    assert cards.counts(db, [s.id])[s.id]['available'] == 2
    assert client.post('/api/guest/orders/%s/dev-pay' % j['no'], headers=tok(j['no'])).json()['status'] == 'delivered'
    st = client.get('/api/guest/orders/' + j['no'], headers=tok(j['no'])).json()
    assert st['kind'] == 'card' and st['product'] == 'Steam Wallet Card (US)' and 'G-' not in str(st)
    m = mails(db, 'card_delivered')[-1]
    assert '/en/register/' in m.body and 'G-1' not in m.body
    # the limit for new customers applies to every guest: 5000 cents a day
    assert cardbuy(client, s, qty=4).json()['error'] == 'over_limit'
    # sign up: the cards are there to show
    assert register(client, db, 'guest@example.com')['claimed'] == {'orders': 0, 'cards': 1}
    assert client.post('/api/cards/orders/%s/reveal' % j['no']).json()['codes'] == ['G-1']


def test_guest_card_paid_with_no_free_stock_waits_behind_earlier_preorders(client, db):
    _, s = product(db)
    first = cardbuy(client, s, email='a@example.com').json()['no']
    client.post('/api/guest/orders/%s/dev-pay' % first, headers=tok(first))
    second = cardbuy(client, s, email='b@example.com').json()['no']
    stock(db, s, 'P-1')                              # the one card goes to the earlier pre-order
    client.post('/api/guest/orders/%s/dev-pay' % second, headers=tok(second))
    db.expire_all()
    assert db.execute(select(CardOrder.status).where(CardOrder.no == first)).scalar_one() == 'delivered'
    assert db.execute(select(CardOrder.status).where(CardOrder.no == second)).scalar_one() == 'preorder'
    assert [m.to for m in mails(db, 'card_preorder')][-1] == 'b@example.com'


def test_reset_password_also_claims(client, db):
    _, s = product(db)
    stock(db, s, 'R-1')
    no = cardbuy(client, s, email='forgot@example.com').json()['no']
    client.post('/api/guest/orders/%s/dev-pay' % no, headers=tok(no))
    assert client.post('/api/auth/code', json={'email': 'forgot@example.com', 'purpose': 'reset', 'lang': 'en'}).status_code == 200
    code, _ = last_code(db, 'forgot@example.com')
    r = client.post('/api/auth/reset', json={'email': 'forgot@example.com', 'code': code, 'password': 'goodpass123'})
    assert r.status_code == 200 and r.json()['claimed'] == {'orders': 0, 'cards': 1}
    assert user(db, 'forgot@example.com').status == 'active'


def test_sign_up_code_for_a_guest_address_is_a_real_code(client, db):
    mac(client, email='g2@example.com')
    client.post('/api/auth/code', json={'email': 'g2@example.com', 'purpose': 'register', 'lang': 'en'})
    db.expire_all()
    kinds = [m.kind for m in db.execute(select(OutMail).where(OutMail.to == 'g2@example.com')).scalars()]
    assert kinds == ['code']                        # not "you already have an account", and nothing about the unpaid order


def test_gateway_return_without_session_goes_to_status_page(client, db, epay_gateway):
    for k, v in (('pay_alipay', '1'), ('epay_gateway', 'https://pay.example.com/'), ('epay_pid', '1001'), ('epay_key', 'k'),
                 ('rate', '7.00')):
        store.put(db, k, v)
    db.commit()
    add_machine(db)
    j = mac(client).json()
    assert 'pay.example.com' in j['pay_url']
    o = db.execute(select(Order).where(Order.no == j['no'])).scalar_one()
    cb = {'pid': '1001', 'trade_no': 'T-9', 'out_trade_no': o.no, 'money': '%d.%02d' % divmod(o.total_cny, 100), 'trade_status': 'TRADE_SUCCESS'}
    cb['sign'] = epay.sign(cb, 'k')
    back = client.get('/api/pay/return', params=dict(cb, l='ja'), follow_redirects=False)
    assert back.headers['location'] == '/ja/order-status/?no=' + o.no
    assert db.execute(select(Order.status).where(Order.no == o.no)).scalar_one() == 'unpaid'
    epay_gateway['trade_no'] = cb['trade_no']
    assert client.get('/api/pay/notify', params=cb, headers={'X-MB': ''}).text == 'success'
    db.expire_all()
    assert db.execute(select(Order.status).where(Order.no == o.no)).scalar_one() == 'delivered'
    assert client.get('/api/pay/usdt/return', params={'no': o.no, 'l': 'en'}, follow_redirects=False).headers['location'] == '/en/order-status/?no=' + o.no


def test_admin_moves_an_unclaimed_order_to_the_right_address(client, db):
    add_machine(db)
    no = mac(client, email='typo@exmaple.com').json()['no']
    client.post('/api/guest/orders/%s/dev-pay' % no, headers=tok(no))
    admin_login(client, db)
    page = client.get('/admin/orders/' + no).text
    assert '未注册' in page and '改提货邮箱' in page and '免注册购买' in page
    t = csrf(client, '/admin/orders/' + no)
    r = client.post('/admin/orders/' + no, data={'csrf': t, 'action': 'move_email', 'email': 'right@example.com'}, follow_redirects=False)
    assert r.status_code == 303
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert o.user.email == 'right@example.com' and o.device.user_id == o.user_id
    assert mails(db, 'delivered')[-1].to == 'right@example.com'
    assert client.get('/admin/users?status=guest').status_code == 200
    # once the address signed up it cannot be moved any more
    client.cookies.clear()
    register(client, db, 'right@example.com')
    assert client.get('/api/devices').json()['devices'][0]['order_no'] == no
    client.cookies.clear()
    db.execute(select(User).where(User.email == 'boss@minibay.test')).scalar_one()
    client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1'})
    t = csrf(client, '/admin/orders/' + no)
    client.post('/admin/orders/' + no, data={'csrf': t, 'action': 'move_email', 'email': 'other@example.com'})
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().user.email == 'right@example.com'


def test_admin_moves_a_card_order(client, db):
    _, s = product(db)
    stock(db, s, 'M-1')
    no = cardbuy(client, s, email='typo@exmaple.com').json()['no']
    client.post('/api/guest/orders/%s/dev-pay' % no, headers=tok(no))
    admin_login(client, db)
    assert '改提货邮箱' in client.get('/admin/cards/orders/' + no).text
    t = csrf(client, '/admin/cards/orders/' + no)
    client.post('/admin/cards/orders/' + no, data={'csrf': t, 'action': 'move_email', 'email': 'right@example.com'})
    db.expire_all()
    assert db.execute(select(CardOrder).where(CardOrder.no == no)).scalar_one().user.email == 'right@example.com'
    assert mails(db, 'card_delivered')[-1].to == 'right@example.com'
    assert '免注册' in client.get('/admin/cards/orders').text


def test_guest_cancel_and_repay(client, db):
    j = mac(client).json()
    assert client.post('/api/guest/orders/%s/pay' % j['no'], headers=tok(j['no'])).json()['no'] == j['no']
    assert client.post('/api/guest/orders/%s/cancel' % j['no'], headers=tok(j['no'])).json()['status'] == 'cancelled'
    assert client.post('/api/guest/orders/%s/pay' % j['no'], headers=tok(j['no'])).status_code == 409
    # a token never opens an order placed while signed in
    signup(client, db, email='member@example.com')
    r = client.post('/api/orders', json=dict(MAC))
    no = r.json()['no']
    assert client.get('/api/guest/orders/' + no, headers=tok(no)).status_code == 404
    assert Device  # imported for the reader: devices follow their order


def test_guest_keeps_the_order_handle_during_gateway_outage(client, monkeypatch):
    def unavailable(db, order):
        raise HTTPException(503, 'pay_unavailable')

    with monkeypatch.context() as outage:
        outage.setattr(payments, 'link', unavailable)
        created = mac(client).json()
    assert created['pay_url'] is None and created['status'] == 'unpaid'
    path = '/api/guest/orders/' + created['no']
    headers = {'X-Order-Token': created['token']}
    assert client.get(path, headers=headers).json()['status'] == 'unpaid'
    assert client.post(path + '/pay', headers=headers).json()['no'] == created['no']
