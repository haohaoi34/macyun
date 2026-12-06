"""Attack surface: headers, CSRF, brute force, replayed one-time codes, IP allowlist, discount abuse, secrets at rest."""
import re
import time

from sqlalchemy import select

from app import mailer, ratelimit, totp
from app.config import settings
from app.models import DiscountCode, OutMail, User
from app.security import hash_password, unseal

from test_flow import M4, admin_login, csrf, signup


def test_security_headers(client, db):
    r = client.get('/api/config')
    assert r.headers['x-content-type-options'] == 'nosniff'
    assert "frame-ancestors 'none'" in r.headers['content-security-policy']
    assert r.headers['cache-control'] == 'no-store'
    r = client.get('/admin/login')
    csp = r.headers['content-security-policy']
    assert "script-src 'self'" in csp and 'unsafe-inline' not in csp.split('script-src')[1].split(';')[0]
    assert r.headers['x-robots-tag'] == 'noindex, nofollow' and r.headers['x-frame-options'] == 'DENY'
    assert 'onsubmit=' not in r.text and '<script src="/admin/static/admin.js?v=' in r.text
    assert client.get('/admin/static/admin.js').status_code == 200


def test_cross_site_requests_are_refused(client, db):
    for path in ('/api/auth/login', '/api/orders', '/api/auth/code', '/api/hosting'):
        assert client.post(path, json={}, headers={'X-MB': ''}).status_code == 400
    admin_login(client, db)
    assert client.post('/admin/settings', data={'rate': '1.00'}).status_code == 400          # no CSRF token
    assert client.post('/admin/settings', data={'rate': '1.00', 'csrf': 'forged'}).status_code == 400


def test_development_docs_describe_the_website_write_guard(client):
    docs = client.get('/api/docs')
    assert docs.status_code == 200
    assert 'connect-src \'self\'' in docs.headers['content-security-policy']
    assert '/api/openapi.json' in docs.text
    spec = client.get('/api/openapi.json').json()
    assert '/api/v1/openapi.json' in spec['info']['description']
    order = spec['paths']['/api/orders']['post']
    assert any(p['name'] == 'X-MB' and p['required'] for p in order['parameters'])
    assert '400' in order['responses'] and '422' not in order['responses']
    callbacks = spec['paths']['/api/pay/notify']
    assert callbacks['get']['operationId'] != callbacks['post']['operationId']
    assert 'parameters' not in callbacks['post'] or all(p['name'] != 'X-MB' for p in callbacks['post']['parameters'])


def test_login_is_rate_limited_without_locking_out_the_owner(client, db):
    signup(client, db)
    client.post('/api/auth/logout')
    for _ in range(10):
        assert client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'wrong-pass1'}).status_code == 401
    assert client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'wrong-pass1'}).status_code == 429
    # the same address from another network can still sign in
    r = client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'}, headers={'X-Forwarded-For': '198.51.100.9'})
    assert r.status_code == 200


def test_unknown_email_and_wrong_password_look_the_same(client, db):
    signup(client, db)
    client.post('/api/auth/logout')
    a = client.post('/api/auth/login', json={'email': 'nobody@example.com', 'password': 'whatever12'})
    b = client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'whatever12'})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()
    t = time.perf_counter(); client.post('/api/auth/login', json={'email': 'nobody2@example.com', 'password': 'whatever12'}); t1 = time.perf_counter() - t
    t = time.perf_counter(); client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'whatever13'}); t2 = time.perf_counter() - t
    assert t1 > t2 / 4          # the unknown address also pays for a password hash


def test_reset_does_not_reveal_accounts(client, db):
    r = client.post('/api/auth/code', json={'email': 'ghost@example.com', 'purpose': 'reset'})
    assert r.json() == {'ok': True}
    assert db.execute(select(OutMail).where(OutMail.to == 'ghost@example.com')).first() is None


def test_verification_codes_are_removed_after_sending(client, db):
    from app import tasks
    signup(client, db)
    tasks.send_mail()
    db.expire_all()
    m = db.execute(select(OutMail).where(OutMail.kind == 'code')).scalar_one()
    assert m.status == 'sent' and not re.search(r'\d{6}', m.body + m.subject)


def test_code_guessing_is_limited(client, db):
    client.post('/api/auth/code', json={'email': 'x@example.com', 'purpose': 'register'})
    for i in range(5):
        r = client.post('/api/auth/register', json={'email': 'x@example.com', 'code': '%06d' % i, 'password': 'goodpass123'})
        assert r.json()['error'] == 'code_wrong'
    r = client.post('/api/auth/register', json={'email': 'x@example.com', 'code': '999999', 'password': 'goodpass123'})
    assert r.json()['error'] == 'code_expired'          # the code is burnt after five tries


def test_discount_cannot_be_stretched_with_unpaid_orders(client, db):
    db.add(DiscountCode(code='ONCE', kind='percent', value=50, per_user=1, max_uses=1))
    db.commit()
    signup(client, db)
    assert client.post('/api/orders', json=dict(M4, months=1, code='ONCE')).status_code == 200
    assert client.post('/api/orders', json=dict(M4, months=1, code='ONCE')).json()['error'] == 'discount_used_up'


def test_order_totals_cannot_be_tampered_with(client, db):
    signup(client, db)
    r = client.post('/api/orders', json=dict(M4, months=1, total=1, rent=1, discount=999999, ai={'claude': {'tier': 2, 'price': 0}}))
    o = client.get('/api/orders/' + r.json()['no']).json()
    assert o['total'] == 9990 + 15000 and o['discount'] == 0
    assert client.post('/api/orders', json=dict(M4, months=2)).json()['error'] == 'bad_term'
    assert client.post('/api/orders', json=dict(M4, memory_gb=999)).json()['error'] == 'bad_memory'


def test_two_step_sign_in(client, db, monkeypatch):
    monkeypatch.setattr(settings, 'admin_require_2fa', True)
    admin_login(client, db)
    # until two-step sign-in is set up, every page leads to the security page
    assert client.get('/admin/', follow_redirects=False).headers['location'] == '/admin/security'
    page = client.get('/admin/security').text
    assert '<svg' in page
    secret = re.search(r'user-select: all[^>]*>([A-Z2-7]{32})<', page).group(1)
    t = csrf(client, '/admin/security')
    assert 'err=' in client.post('/admin/security', data={'csrf': t, 'action': 'enable', 'otp': '000000'}, follow_redirects=False).headers['location']
    code = totp.code_at(secret, int(time.time() // 30))
    client.post('/admin/security', data={'csrf': t, 'action': 'enable', 'otp': code})
    assert client.get('/admin/', follow_redirects=False).status_code == 200
    # a new sign-in needs a fresh code; the code just used cannot be replayed
    client.cookies.clear()
    r = client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1', 'otp': code}, follow_redirects=False)
    assert r.status_code == 200 and '不正确' in r.text
    r = client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1'}, follow_redirects=False)
    assert r.status_code == 200
    nxt = totp.code_at(secret, int(time.time() // 30) + 1)
    r = client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1', 'otp': nxt}, follow_redirects=False)
    assert r.status_code == 303
    db.expire_all()
    u = db.execute(select(User).where(User.email == 'boss@minibay.test')).scalar_one()
    assert u.totp_enabled and unseal(u.totp_secret) == secret and u.totp_secret != secret     # stored encrypted
    assert db.execute(select(OutMail).where(OutMail.subject.like('%后台登录提醒%'))).first()


def test_totp_matches_rfc6238():
    secret = 'GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ'          # RFC 6238 test key "12345678901234567890"
    assert totp.code_at(secret, 59 // 30) == '287082'
    assert totp.code_at(secret, 1111111109 // 30) == '081804'
    assert totp.verify(secret, '081804', at=1111111109) == 1111111109 // 30
    assert totp.verify(secret, '081804', last_step=1111111109 // 30, at=1111111109) is None


def test_admin_ip_allowlist(client, db, monkeypatch):
    monkeypatch.setattr(settings, 'admin_allow_ips', ['10.0.0.0/8'])
    assert client.get('/admin/login').status_code == 404
    assert client.get('/admin/login', headers={'X-Forwarded-For': '10.1.2.3'}).status_code == 200


def test_payment_callback_cannot_be_forged(client, db):
    from app import epay, store
    store.put(db, 'epay_gateway', 'https://pay.example.com/'); store.put(db, 'epay_pid', '1001'); store.put(db, 'epay_key', 'k')
    db.commit()
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    base = {'pid': '1001', 'trade_no': 'T', 'out_trade_no': no, 'money': '719.28', 'trade_status': 'TRADE_SUCCESS'}
    for bad in (dict(base, sign=epay.sign(base, 'wrong-key')), dict(base, pid='9999', sign=epay.sign(dict(base, pid='9999'), 'k')),
                dict(base, trade_status='WAIT_BUYER_PAY', sign=epay.sign(dict(base, trade_status='WAIT_BUYER_PAY'), 'k'))):
        assert client.get('/api/pay/notify', params=bad, headers={'X-MB': ''}).text == 'fail'
    assert client.get('/api/orders/' + no).json()['status'] == 'unpaid'


def test_users_cannot_reach_each_others_machines(client, db):
    from test_flow import add_machine
    signup(client, db, email='a@example.com')
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/dev/pay/' + no)
    dev_id = client.get('/api/devices').json()['devices'][0]['id']
    client.post('/api/auth/logout')
    signup(client, db, email='b@example.com')
    assert client.get('/api/devices').json()['devices'] == []
    assert client.post('/api/devices/%d/renew' % dev_id, json={'months': 1}).status_code == 404
    assert client.get('/admin/devices/%d' % dev_id, follow_redirects=False).status_code == 303
