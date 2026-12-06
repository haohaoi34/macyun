"""End to end: sign-up by email code, discount codes, ordering, payment, automatic delivery, pre-orders, renewals."""
import re
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from sqlalchemy import select

from app import epay, fulfill, store
from app.models import Device, DiscountCode, Machine, Order, OutMail, User, now
from app.security import hash_password, seal

M4 = {'model': 'Mac mini', 'chip': 'M4', 'cpu': 10, 'gpu': 10, 'memory_gb': 16, 'storage_gb': 256}


def last_code(db, email):
    db.expire_all()
    m = db.execute(select(OutMail).where(OutMail.to == email, OutMail.kind == 'code').order_by(OutMail.id.desc())).scalars().first()
    return re.search(r'(?<!\d)(\d{6})(?!\d)', m.body).group(1), m


def signup(client, db, email='buyer@example.com', lang='de'):
    r = client.post('/api/auth/code', json={'email': email, 'purpose': 'register', 'lang': lang})
    assert r.status_code == 200, r.text
    code, mail = last_code(db, email)
    r = client.post('/api/auth/register', json={'email': email, 'code': code, 'password': 'goodpass123', 'lang': lang})
    assert r.status_code == 200, r.text
    return mail


def add_machine(db, label='TPE-01', **spec):
    s = dict(M4, **spec)
    m = Machine(label=label, ip='203.0.113.10', ssh_user='mac', ssh_password=seal('ssh-secret'), uu_code='UU123456',
                uu_password=seal('uu-pass'), sunlogin_id='987 654 321', sunlogin_code=seal('sun-pass'), status='available', **s)
    db.add(m)
    db.commit()
    return m


def test_api_requires_header(client):
    r = client.post('/api/auth/login', json={'email': 'a@b.co', 'password': 'x'}, headers={'X-MB': ''})
    assert r.status_code == 400


def test_signup_mail_is_localized_and_login_works(client, db):
    mail = signup(client, db, lang='de')
    assert 'Dein Bestätigungscode lautet' in mail.body and mail.subject.startswith('Dein Registrierungscode')
    assert client.get('/api/me').json()['email'] == 'buyer@example.com'
    client.post('/api/auth/logout')
    assert client.get('/api/me').status_code == 401
    assert client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'wrong1234'}).status_code == 401
    assert client.post('/api/auth/login', json={'email': 'BUYER@example.com', 'password': 'goodpass123'}).status_code == 200


def test_wrong_code_and_taken_email(client, db):
    client.post('/api/auth/code', json={'email': 'x@example.com', 'purpose': 'register'})
    r = client.post('/api/auth/register', json={'email': 'x@example.com', 'code': '000000', 'password': 'goodpass123'})
    assert r.json()['error'] in ('code_wrong',)
    code, _ = last_code(db, 'x@example.com')
    assert client.post('/api/auth/register', json={'email': 'x@example.com', 'code': code, 'password': 'short'}).json()['error'] == 'weak_password'
    assert client.post('/api/auth/register', json={'email': 'x@example.com', 'code': code, 'password': 'goodpass123'}).status_code == 200
    from app import ratelimit
    ratelimit._hits.clear()
    # an address that already has an account gets the same answer as a new one (nobody can probe who is registered),
    # and its owner gets an email saying someone tried to sign up with it; no sign-up code is sent
    r = client.post('/api/auth/code', json={'email': 'x@example.com', 'purpose': 'register', 'lang': 'de'})
    assert r.status_code == 200 and r.json() == {'ok': True}
    m = db.execute(select(OutMail).where(OutMail.to == 'x@example.com').order_by(OutMail.id.desc())).scalars().first()
    assert m.kind == 'exists' and 'Registrierungscode' in m.body
    assert client.post('/api/auth/register', json={'email': 'x@example.com', 'code': '123456', 'password': 'goodpass123'}).json()['error'] == 'code_expired'


def test_password_reset(client, db):
    signup(client, db)
    client.post('/api/auth/logout')
    from app import ratelimit
    ratelimit._hits.clear()
    assert client.post('/api/auth/code', json={'email': 'buyer@example.com', 'purpose': 'reset', 'lang': 'fr'}).status_code == 200
    code, mail = last_code(db, 'buyer@example.com')
    assert 'réinitialisation' in mail.subject
    r = client.post('/api/auth/reset', json={'email': 'buyer@example.com', 'code': code, 'password': 'newpass456'})
    assert r.status_code == 200
    assert client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'newpass456'}).status_code == 200


def test_order_in_stock_is_delivered_at_once(client, db):
    signup(client, db, lang='ja')
    add_machine(db)
    assert 'Mac mini|M4|10|10|16|256' in client.get('/api/stock').json()['in_stock']
    q = client.post('/api/quote', json=dict(M4, months=3, ai={'claude': {'tier': 1, 'guard': True}})).json()
    assert q['in_stock'] and q['rent'] == 28472 and q['total'] == 28472 + 4000 * 3
    assert q['total_cny'] == round(q['total'] * 7.2)
    r = client.post('/api/orders', json=dict(M4, months=3, ai={'claude': {'tier': 1, 'guard': True}}, pay_method='alipay',
                                             contact='wx_abc', lang='ja'))
    assert r.status_code == 200, r.text
    no = r.json()['no']
    assert client.get('/api/orders/' + no).json()['status'] == 'unpaid'
    o = client.post('/api/dev/pay/' + no).json()
    assert o['status'] == 'delivered'
    dev = client.get('/api/devices').json()['devices'][0]
    assert dev['status'] == 'active'
    assert dev['access'] == {'ip': '203.0.113.10', 'ssh_user': 'mac', 'ssh_password': 'ssh-secret', 'uu_code': 'UU123456',
                             'uu_password': 'uu-pass', 'sunlogin_id': '987 654 321', 'sunlogin_code': 'sun-pass'}
    assert dev['ai'][0]['status'] == 'pending' and dev['ai'][0]['guard'] is True
    db.expire_all()
    mails = db.execute(select(OutMail).where(OutMail.kind.in_(('delivered', 'admin')))).scalars().all()
    customer = next(m for m in mails if m.kind == 'delivered')
    assert customer.subject.startswith('【macyun】Mac のご利用準備が整いました') and 'ssh-secret' not in customer.body
    assert 'AI サブスクリプション' in customer.body
    assert any(m.to == 'ops@minibay.test' and '已自动开通' in m.subject for m in mails)
    assert db.get(Machine, 1).status == 'rented'
    assert 'Mac mini|M4|10|10|16|256' not in client.get('/api/stock').json()['in_stock']


def test_out_of_stock_becomes_preorder_then_auto_delivered(client, db):
    signup(client, db, lang='ru')
    q = client.post('/api/quote', json=dict(M4, months=1)).json()
    assert q['in_stock'] is False and q['preorder_hours'] == 72
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='usdt', lang='ru')).json()['no']
    o = client.post('/api/dev/pay/' + no).json()
    assert o['status'] == 'preorder'
    db.expire_all()
    order = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert abs((order.deadline_at - order.paid_at) - timedelta(hours=72)) < timedelta(seconds=1)
    dev = client.get('/api/devices').json()['devices'][0]
    assert dev['status'] == 'pending' and dev['deadline_at'] and 'access' not in dev
    pre = db.execute(select(OutMail).where(OutMail.kind == 'preorder')).scalar_one()
    assert 'в течение 72 часов' in pre.subject and 'МСК' in pre.body
    add_machine(db)
    assert fulfill.serve_preorders(db) == 1
    db.commit()
    dev = client.get('/api/devices').json()['devices'][0]
    assert dev['status'] == 'active' and dev['access']['uu_code'] == 'UU123456'
    assert client.get('/api/orders/' + no).json()['status'] == 'delivered'


def test_preorders_are_served_oldest_first(client, db):
    signup(client, db, email='first@example.com')
    a = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/dev/pay/' + a)
    client.post('/api/auth/logout')
    signup(client, db, email='second@example.com')
    b = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/dev/pay/' + b)
    add_machine(db)
    fulfill.serve_preorders(db)
    db.commit()
    db.expire_all()
    status = {o.no: o.status for o in db.execute(select(Order)).scalars()}
    assert status == {a: 'delivered', b: 'preorder'}


def test_discount_code_only_reduces_machine_rent(client, db):
    signup(client, db)
    db.add(DiscountCode(code='SAVE20', kind='percent', value=20, per_user=1, max_uses=10))
    db.add(DiscountCode(code='STUDIO', kind='fixed', value=5000, model='Mac Studio'))
    db.add(DiscountCode(code='OLD', kind='percent', value=50, ends_at=now() - timedelta(days=1)))
    db.add(DiscountCode(code='LONG', kind='fixed', value=100000, min_months=6))
    db.commit()
    body = dict(M4, months=1, ai={'claude': {'tier': 2}})
    q = client.post('/api/quote', json=dict(body, code=' save20 ')).json()
    assert q['code'] == 'SAVE20' and q['discount'] == 1998 and q['total'] == 9990 - 1998 + 15000
    assert client.post('/api/quote', json=dict(body, code='STUDIO')).json()['code_error'] == 'wrong_model'
    assert client.post('/api/quote', json=dict(body, code='OLD')).json()['code_error'] == 'expired'
    assert client.post('/api/quote', json=dict(body, code='NOPE')).json()['code_error'] == 'invalid'
    assert client.post('/api/quote', json=dict(body, code='LONG')).json()['code_error'] == 'min_months'
    q = client.post('/api/quote', json=dict(body, months=6, code='LONG')).json()
    assert q['discount'] == q['rent'] and q['total'] == q['ai_monthly'] * 6      # capped at the rent, AI still charged
    assert client.post('/api/orders', json=dict(body, code='OLD')).json()['error'] == 'discount_expired'
    no = client.post('/api/orders', json=dict(body, code='SAVE20')).json()['no']
    client.post('/api/dev/pay/' + no)
    db.expire_all()
    assert db.execute(select(DiscountCode).where(DiscountCode.code == 'SAVE20')).scalar_one().used_count == 1
    assert client.post('/api/quote', json=dict(body, code='SAVE20')).json()['code_error'] == 'already_used'


def test_full_discount_needs_no_payment(client, db):
    signup(client, db)
    add_machine(db)
    db.add(DiscountCode(code='FREE', kind='percent', value=100))
    db.commit()
    r = client.post('/api/orders', json=dict(M4, months=1, code='FREE')).json()
    assert r['pay_url'] is None and r['status'] == 'delivered'


def test_epay_notify_marks_paid_once(client, db, epay_gateway):
    epay_gateway['trade_no'] = '2026120322001'
    store.put(db, 'epay_gateway', 'https://pay.example.com/')
    store.put(db, 'epay_pid', '1001')
    store.put(db, 'epay_key', 'merchantkey')
    store.put(db, 'rate', '7.10')
    db.commit()
    signup(client, db, lang='en')
    add_machine(db)
    r = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay', lang='en')).json()
    url = urlparse(r['pay_url'])
    assert url.netloc == 'pay.example.com' and url.path == '/submit.php'
    p = {k: v[0] for k, v in parse_qs(url.query).items()}
    assert p['money'] == '709.29' and p['type'] == 'alipay' and epay.verify(p, 'merchantkey')   # 99.90 x 7.10
    cb = {'pid': '1001', 'trade_no': '2026120322001', 'out_trade_no': r['no'], 'type': 'alipay', 'name': p['name'],
          'money': '709.29', 'trade_status': 'TRADE_SUCCESS'}
    forged = dict(cb, sign='0' * 32, sign_type='MD5')
    assert client.get('/api/pay/notify', params=forged, headers={'X-MB': ''}).text == 'fail'
    short = dict(cb, money='1.00')
    short['sign'] = epay.sign(short, 'merchantkey')
    assert client.get('/api/pay/notify', params=short, headers={'X-MB': ''}).text == 'fail'
    good = dict(cb, sign=epay.sign(cb, 'merchantkey'), sign_type='MD5')
    returned = client.get('/api/pay/return', params=good, follow_redirects=False)
    assert returned.status_code == 303
    assert client.get('/api/orders/' + r['no']).json()['status'] == 'unpaid'
    assert client.get('/api/pay/notify', params=good, headers={'X-MB': ''}).text == 'success'
    assert client.get('/api/pay/notify', params=good, headers={'X-MB': ''}).text == 'success'      # repeated: no-op
    db.expire_all()
    assert db.execute(select(Device)).scalars().all().__len__() == 1
    o = db.execute(select(Order)).scalar_one()
    assert o.status == 'delivered' and o.trade_no == '2026120322001' and o.total_cny == 70929
    r = client.get('/api/pay/return', params=dict(good, l='en'), headers={'X-MB': ''}, follow_redirects=False)
    assert r.status_code == 303 and r.headers['location'] == '/en/orders/?no=' + o.no


def test_late_payment_after_cancel_is_honoured(client, db):
    store.put(db, 'epay_gateway', 'https://pay.example.com/')
    store.put(db, 'epay_pid', '1001')
    store.put(db, 'epay_key', 'k')
    db.commit()
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    o.created_at = now() - timedelta(minutes=31)
    db.commit()
    assert fulfill.cancel_stale(db) == 1
    db.commit()
    cb = {'pid': '1001', 'trade_no': 'T1', 'out_trade_no': no, 'money': '%d.%02d' % divmod(o.total_cny, 100), 'trade_status': 'TRADE_SUCCESS'}
    cb['sign'] = epay.sign(cb, 'k')
    assert client.post('/api/pay/notify', data=cb, headers={'X-MB': ''}).text == 'success'
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().status == 'preorder'


def test_renewal_extends_rental(client, db):
    signup(client, db, lang='es')
    add_machine(db)
    assert client.post('/api/quote', json=dict(M4, months=1, ai={'gemini': {'tier': 1}})).json()['error'] == 'bad_ai'
    no = client.post('/api/orders', json=dict(M4, months=1, ai={'claude': {'tier': 1}})).json()['no']
    client.post('/api/dev/pay/' + no)
    dev = client.get('/api/devices').json()['devices'][0]
    end1 = dev['ends_at']
    r = client.post('/api/devices/%d/renew' % dev['id'], json={'months': 3, 'pay_method': 'alipay', 'lang': 'es'}).json()
    o = client.get('/api/orders/' + r['no']).json()
    assert o['kind'] == 'renew' and o['ai'][0]['provider'] == 'claude' and o['total'] == 28472 + 3000 * 3
    client.post('/api/dev/pay/' + r['no'])
    dev2 = client.get('/api/devices').json()['devices'][0]
    assert dev2['ends_at'] > end1 and dev2['status'] == 'active'
    db.expire_all()
    mail = db.execute(select(OutMail).where(OutMail.kind == 'renewed')).scalar_one()
    assert mail.subject == 'Renovación confirmada (pedido %s)' % r['no']


def test_expiry_and_release(client, db):
    signup(client, db)
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/dev/pay/' + no)
    d = db.execute(select(Device)).scalar_one()
    d.ends_at = now() - timedelta(days=1)
    db.commit()
    detail = client.get('/api/devices').json()['devices'][0]
    assert detail['status'] == 'expired' and 'access' not in detail and detail['self']['reboot'] == 'inactive'
    assert client.get('/api/overview').json()['devices'][0]['status'] == 'expired'
    assert db.scalar(select(Device.id).where(Device.effective_status == 'expired')) == d.id
    fulfill.expire(db)
    db.commit()
    dev = client.get('/api/devices').json()['devices'][0]
    assert dev['status'] == 'expired' and 'access' not in dev
    d.ends_at = now() - timedelta(days=8)
    db.commit()
    fulfill.expire(db)
    db.commit()
    db.expire_all()
    assert db.get(Device, d.id).status == 'released' and db.get(Machine, 1).status == 'recycle'


def test_other_users_cannot_see_orders(client, db):
    signup(client, db, email='a@example.com')
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/auth/logout')
    signup(client, db, email='b@example.com')
    assert client.get('/api/orders/' + no).status_code == 404
    assert client.post('/api/dev/pay/' + no).status_code == 404


def test_hosting_request(client, db):
    r = client.post('/api/hosting', json={'device_type': 'Mac Studio', 'quantity': 2, 'email': 'h@example.com', 'spec': 'M2 Ultra'})
    assert r.status_code == 200
    db.expire_all()
    assert db.execute(select(OutMail).where(OutMail.kind == 'admin')).scalar_one().subject.startswith('[macyun 后台] 新的托管申请')


# ---------- back office ----------

def admin_login(client, db):
    db.add(User(email='boss@minibay.test', password_hash=hash_password('adminpass1'), role='admin', admin_role='owner', lang='zh-CN'))
    db.commit()
    r = client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1'}, follow_redirects=False)
    assert r.status_code == 303


def csrf(client, path):
    return re.search(r'name="csrf" value="([0-9a-f]+)"', client.get(path).text).group(1)


def test_admin_requires_admin(client, db):
    assert client.get('/admin/', follow_redirects=False).headers['location'] == '/admin/login'
    signup(client, db)
    assert client.get('/admin/', follow_redirects=False).status_code == 303


def test_admin_pages_render(client, db):
    signup(client, db)
    add_machine(db)
    db.add(DiscountCode(code='WELCOME', kind='percent', value=10))
    db.commit()
    no = client.post('/api/orders', json=dict(M4, months=1, ai={'claude': {'tier': 2, 'guard': True}})).json()['no']
    client.post('/api/dev/pay/' + no)
    client.post('/api/auth/logout')
    admin_login(client, db)
    for path in ['/admin/', '/admin/users', '/admin/users/1', '/admin/orders', '/admin/orders/' + no, '/admin/devices',
                 '/admin/devices?status=ai', '/admin/devices/1', '/admin/machines', '/admin/machines/1', '/admin/machines/new',
                 '/admin/discounts', '/admin/discounts/1', '/admin/discounts/new', '/admin/hosting', '/admin/tickets', '/admin/tickets?status=all', '/admin/settings',
                 '/admin/mail', '/admin/audit']:
        r = client.get(path)
        assert r.status_code == 200, (path, r.text[:500])
    assert 'buyer@example.com' in client.get('/admin/users?q=buyer').text


def test_admin_actions(client, db):
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=1, ai={'claude': {'tier': 2}})).json()['no']
    client.post('/api/dev/pay/' + no)
    client.post('/api/auth/logout')
    admin_login(client, db)
    # without a CSRF token nothing happens
    assert client.post('/admin/machines/new', data={'label': 'X'}).status_code == 400
    # adding a matching machine delivers the waiting pre-order
    t = csrf(client, '/admin/machines/new')
    r = client.post('/admin/machines/new', data={'csrf': t, 'label': 'TPE-07', 'spec': 'Mac mini|M4|10|10|16|256', 'status': 'available',
                                                 'ip': '198.51.100.7', 'ssh_user': 'mac', 'ssh_password': 'pw1', 'uu_code': 'U7',
                                                 'uu_password': 'up7', 'sunlogin_id': 'S7', 'sunlogin_code': 'sp7'})
    assert r.status_code == 200 and '自动开通了 1 个预定订单' in r.text
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert o.status == 'delivered'
    m = db.execute(select(Machine)).scalar_one()
    assert m.ssh_password != 'pw1' and m.status == 'rented'       # stored encrypted
    # mark the AI subscription as activated on the machine
    t = csrf(client, '/admin/devices/%d' % o.device_id)
    client.post('/admin/devices/%d' % o.device_id, data={'csrf': t, 'action': 'ai_on', 'provider': 'claude'})
    db.expire_all()
    assert db.get(Device, o.device_id).ai[0]['status'] == 'active'
    # user management: disable signs the user out
    uid = db.execute(select(User.id).where(User.email == 'buyer@example.com')).scalar_one()
    t = csrf(client, '/admin/users/%d' % uid)
    client.post('/admin/users/%d' % uid, data={'csrf': t, 'action': 'disable'})
    db.expire_all()
    assert db.get(User, uid).status == 'disabled'
    password_hash = db.get(User, uid).password_hash
    r = client.post('/admin/users/%d' % uid, data={'csrf': t, 'action': 'reset_password'}, follow_redirects=False)
    assert r.status_code == 303 and 'err=' in r.headers['location']
    db.expire_all()
    assert db.get(User, uid).password_hash == password_hash
    # discount code and settings
    t = csrf(client, '/admin/discounts/new')
    r = client.post('/admin/discounts/new', data={'csrf': t, 'code': 'spring-26', 'kind': 'fixed', 'value': '19.90', 'min_months': '3',
                                                  'per_user': '1', 'active': 'on'})
    assert 'SPRING-26' in r.text
    db.expire_all()
    d = db.execute(select(DiscountCode)).scalar_one()
    assert d.value == 1990 and d.min_months == 3
    t = csrf(client, '/admin/settings')
    client.post('/admin/settings', data={'csrf': t, 'rate': '7.05', 'epay_gateway': 'https://pay.example.com/', 'epay_pid': '88',
                                         'epay_key': 'secret', 'pay_alipay': 'on', 'site_name': 'macyun'})
    db.expire_all()
    assert str(store.rate(db)) == '7.05' and store.get(db, 'epay_key') == 'secret' and store.pay_methods(db) == ['alipay']
    from app.models import Setting
    assert db.get(Setting, 'epay_key').value != 'secret'


def test_every_language_renders_every_email(client, db):
    from app import mailer
    from app.mail_texts import T
    add_machine(db)
    for i, lang in enumerate(T):
        add_machine(db, label='M%d' % i)
    for i, lang in enumerate(T):
        signup(client, db, email='u%d@example.com' % i, lang=lang)
        no = client.post('/api/orders', json=dict(M4, months=12, lang=lang, ai={'claude': {'tier': 1, 'guard': True}})).json()['no']
        client.post('/api/dev/pay/' + no)
        r = client.post('/api/devices/%d/renew' % client.get('/api/devices').json()['devices'][0]['id'], json={'months': 1, 'lang': lang}).json()
        client.post('/api/dev/pay/' + r['no'])
        client.post('/api/auth/logout')
    db.expire_all()
    o = db.execute(select(Order).where(Order.kind == 'new')).scalars().first()
    for lang in T:
        o.lang = lang
        o.status, o.deadline_at = 'preorder', now()
        mailer.send_preorder(o)
    db.rollback()
    mails = db.execute(select(OutMail).where(OutMail.kind.in_(('delivered', 'renewed')))).scalars().all()
    assert len(mails) == 2 * len(T)
    for m in mails:
        assert '{' not in m.body and '{' not in m.subject, m.body


def test_worker_sends_mail_and_runs_maintenance(client, db, caplog):
    from app import tasks
    signup(client, db)
    assert tasks.send_mail() >= 1
    db.expire_all()
    assert db.execute(select(OutMail)).scalars().first().status == 'sent'
    assert tasks.maintenance() == {'pay_reminded': 0, 'cancelled': 0, 'wipe_warned': 0, 'served': 0, 'renewed': 0, 'expired': 0, 'reminded': 0, 'warned': 0, 'topups_cancelled': 0, 'overdue': 0, 'cards_cancelled': 0, 'cards_late': 0,
                                   'timeouts': 0, 'alerts': 0}
