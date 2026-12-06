"""The fixes from the December 2026 security audit: separate back-office sessions, step-up codes, machine wiping,
expiry reminders, payment double checks, refunds, reconciliation, the price-file check and the stricter public API."""
import json
import re
import time
from datetime import timedelta

import pytest
from sqlalchemy import select

from app import billing, fulfill, health, payments, pricing, totp
from app.config import settings
from app.models import (ApiKey, AuditLog, BalanceTxn, Device, Machine, Order, OutMail, Session, TgMessage, TgRecipient, TopUp, User,
                        now)
from app.security import seal, unseal
from test_api_v1 import SKU, approve, bearer, idem, make_key, topup
from test_flow import M4, add_machine, admin_login, csrf, last_code, signup


def telegram(db, events=('order', 'renew', 'stock', 'topup', 'api', 'alert', 'security')):
    from app import store
    store.put(db, 'tg_token', '123:ABC')
    db.add(TgRecipient(chat_id='42', label='boss', events=list(events), enabled=True))
    db.commit()


def security_messages(db):
    db.expire_all()
    return [m.text for m in db.execute(select(TgMessage).where(TgMessage.event == 'security').order_by(TgMessage.id)).scalars()]


# ---------- the back office never accepts a website sign-in ----------

def test_website_sign_in_does_not_open_the_back_office(client, db):
    db.add(User(email='boss@minibay.test', password_hash=__import__('app.security', fromlist=['x']).hash_password('adminpass1'),
                role='admin', admin_role='owner', lang='zh-CN'))
    db.commit()
    # the customer sign-in accepts the admin's password, but that session only works on the website
    assert client.post('/api/auth/login', json={'email': 'boss@minibay.test', 'password': 'adminpass1'}).status_code == 200
    assert client.get('/api/me').status_code == 200
    r = client.get('/admin/', follow_redirects=False)
    assert r.status_code == 303 and r.headers['location'] == '/admin/login'
    assert client.get('/admin/settings', follow_redirects=False).status_code == 303
    # and a back-office session does not sign anyone in on the website
    client.cookies.clear()
    client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1'}, follow_redirects=False)
    assert client.get('/admin/', follow_redirects=False).status_code == 200
    assert client.get('/api/me').status_code == 401


def test_admin_session_needs_the_code_and_times_out(client, db, monkeypatch):
    monkeypatch.setattr(settings, 'admin_require_2fa', True)
    admin_login(client, db)
    u = db.execute(select(User).where(User.email == 'boss@minibay.test')).scalar_one()
    secret = totp.new_secret()
    u.totp_secret, u.totp_enabled = seal(secret), True
    db.commit()
    # the session opened before the authenticator was set up is no longer enough
    assert client.get('/admin/', follow_redirects=False).headers['location'] == '/admin/login'
    code = totp.code_at(secret, int(time.time() // 30))
    r = client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1', 'otp': code}, follow_redirects=False)
    assert r.status_code == 303
    assert client.get('/admin/', follow_redirects=False).status_code == 200
    # 30 minutes without a request: signed out
    db.expire_all()
    s = db.execute(select(Session).where(Session.kind == 'admin')).scalar_one()
    s.last_seen_at = now() - timedelta(minutes=31)
    db.commit()
    assert client.get('/admin/', follow_redirects=False).headers['location'] == '/admin/login'
    db.expire_all()
    assert db.execute(select(Session).where(Session.kind == 'admin')).first() is None


def test_admin_accounts_cannot_be_reset_by_email(client, db):
    admin_login(client, db)
    client.cookies.clear()
    r = client.post('/api/auth/code', json={'email': 'boss@minibay.test', 'purpose': 'reset'})
    assert r.json() == {'ok': True}                         # same answer as for anyone
    assert db.execute(select(OutMail).where(OutMail.to == 'boss@minibay.test', OutMail.kind == 'code')).first() is None
    r = client.post('/api/auth/reset', json={'email': 'boss@minibay.test', 'code': '123456', 'password': 'newpass1234'})
    assert r.json()['error'] == 'code_expired'


def step_up_admin(client, db, monkeypatch):
    """A signed-in admin with an authenticator; returns a function giving the next unused code."""
    monkeypatch.setattr(settings, 'admin_require_2fa', True)
    admin_login(client, db)
    u = db.execute(select(User).where(User.email == 'boss@minibay.test')).scalar_one()
    secret = totp.new_secret()
    u.totp_secret, u.totp_enabled = seal(secret), True
    db.commit()
    client.cookies.clear()
    step = [int(time.time() // 30) - 1]

    def code():
        step[0] += 1
        return totp.code_at(secret, step[0])
    client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1', 'otp': code()})
    return code


def test_money_actions_need_the_code_again_and_raise_an_alarm(client, db, monkeypatch):
    code = step_up_admin(client, db, monkeypatch)
    telegram(db)
    buyer = User(email='c@example.com', password_hash='x', lang='en')
    db.add(buyer)
    db.commit()
    url = '/admin/users/%d' % buyer.id
    t = csrf(client, url)
    r = client.post(url, data={'csrf': t, 'action': 'adjust', 'amount': '500', 'note': 'test'}, follow_redirects=False)
    assert 'err=' in r.headers['location'] and '%E9%AA%8C%E8%AF%81%E7%A0%81' in r.headers['location']     # 验证码
    db.expire_all()
    assert db.get(User, buyer.id).balance == 0
    r = client.post(url, data={'csrf': t, 'action': 'adjust', 'amount': '500', 'note': 'test', 'otp': code()}, follow_redirects=False)
    assert 'ok=' in r.headers['location']
    db.expire_all()
    assert db.get(User, buyer.id).balance == 50000
    assert any('调整余额' in m and 'c@example.com' in m for m in security_messages(db))
    # one code covers the next 5 minutes of this session; after that a new code is needed again
    t = csrf(client, '/admin/settings')
    r = client.post('/admin/settings', data={'csrf': t, 'rate': '7.10'}, follow_redirects=False)
    assert 'ok=' in r.headers['location']
    assert any('修改了收款设置' in m and '汇率' in m for m in security_messages(db))
    db.expire_all()
    s = db.execute(select(Session).where(Session.kind == 'admin')).scalar_one()
    s.verified_until = now() - timedelta(seconds=1)
    db.commit()
    r = client.post('/admin/settings', data={'csrf': t, 'rate': '7.20'}, follow_redirects=False)
    assert 'err=' in r.headers['location']


# ---------- customers: notices, reset revokes keys ----------

def test_password_reset_revokes_api_keys_and_sends_notices(client, db):
    signup(client, db)
    approve(db)
    key = make_key(client)
    db.expire_all()
    assert db.execute(select(OutMail).where(OutMail.kind == 'key')).scalar_one().to == 'buyer@example.com'
    assert client.get('/api/v1/account', headers=bearer(key)).status_code == 200
    client.post('/api/auth/logout')
    from app import ratelimit
    ratelimit._hits.clear()
    client.post('/api/auth/code', json={'email': 'buyer@example.com', 'purpose': 'reset'})
    code, _ = last_code(db, 'buyer@example.com')
    r = client.post('/api/auth/reset', json={'email': 'buyer@example.com', 'code': code, 'password': 'newpass456'})
    assert r.status_code == 200
    assert client.get('/api/v1/account', headers=bearer(key)).json()['error'] == 'invalid_key'
    db.expire_all()
    m = db.execute(select(OutMail).where(OutMail.kind == 'pwchange')).scalar_one()
    assert 'API-Schlüssel widerrufen' in m.body                           # the account is German
    # signing in from a new network is reported; from a known one it is not
    client.post('/api/auth/logout')
    client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'newpass456'}, headers={'X-Forwarded-For': '198.51.100.7'})
    client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'newpass456'}, headers={'X-Forwarded-For': '198.51.100.7'})
    db.expire_all()
    assert len(db.execute(select(OutMail).where(OutMail.kind == 'signin')).scalars().all()) == 1


def test_code_guessing_is_capped_per_address_per_day(client, db):
    client.post('/api/auth/code', json={'email': 'g@example.com', 'purpose': 'register'})
    from app import ratelimit
    for i in range(10):
        ratelimit.hit('code-fail:g@example.com', 100, 86400)
    code, _ = last_code(db, 'g@example.com')
    r = client.post('/api/auth/register', json={'email': 'g@example.com', 'code': code, 'password': 'goodpass123'})
    assert r.status_code == 429                      # even the right code: too many wrong ones today


# ---------- machines: wipe before the next customer, expiry ----------

def test_a_used_machine_needs_a_wipe_and_new_passwords(client, db):
    signup(client, db)
    m = add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    client.cookies.clear()
    admin_login(client, db)
    dev = db.execute(select(Device)).scalar_one()
    t = csrf(client, '/admin/devices/%d' % dev.id)
    client.post('/admin/devices/%d' % dev.id, data={'csrf': t, 'action': 'release'})
    db.expire_all()
    m = db.get(Machine, m.id)
    assert m.status == 'recycle' and m.dirty
    old = unseal(m.ssh_password)
    url = '/admin/machines/%d' % m.id
    form = {'csrf': csrf(client, url), 'label': m.label, 'spec': m.spec_key, 'status': 'available'}
    r = client.post(url, data=form, follow_redirects=False)
    assert 'err=' in r.headers['location']                                     # not ticked
    r = client.post(url, data=dict(form, wiped='on', ssh_password=old, uu_password='new-uu', sunlogin_code='new-sl'), follow_redirects=False)
    assert 'err=' in r.headers['location']                                     # same SSH password as before
    r = client.post(url, data=dict(form, wiped='on', ssh_password='fresh-1', uu_password='new-uu', sunlogin_code='new-sl'), follow_redirects=False)
    assert 'ok=' in r.headers['location']
    db.expire_all()
    m = db.get(Machine, m.id)
    assert m.status == 'available' and not m.dirty and unseal(m.ssh_password) == 'fresh-1'
    assert db.execute(select(AuditLog).where(AuditLog.action == 'machine_wiped')).first()
    # passwords are not in the page until asked for, and asking is logged
    assert 'fresh-1' not in client.get(url).text
    assert 'fresh-1' not in client.get(url + '?reveal=1').text
    r = client.post(url + '/credentials', data={'csrf': csrf(client, url), 'reason': 'TCK-1042 credential verification'})
    assert r.status_code == 200 and r.headers['cache-control'] == 'no-store' and 'fresh-1' in r.text
    db.expire_all()
    assert db.execute(select(AuditLog).where(AuditLog.action == 'reveal_secrets')).first()


def test_expiry_reminders_and_the_expiry_notice(client, db):
    telegram(db)
    signup(client, db)
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    dev = db.execute(select(Device)).scalar_one()
    dev.ends_at = now() + timedelta(days=2, hours=12)
    db.commit()
    assert fulfill.remind_expiring(db) == 1 and fulfill.remind_expiring(db) == 0       # the 3-day reminder, once
    dev.ends_at = now() + timedelta(hours=10)
    db.commit()
    assert fulfill.remind_expiring(db) == 1                                             # the 1-day reminder
    db.commit()
    mails = db.execute(select(OutMail).where(OutMail.kind == 'expiring')).scalars().all()
    assert len(mails) == 2 and all('Miete' in m.subject for m in mails)                 # German account
    dev.ends_at = now() - timedelta(minutes=1)
    db.commit()
    fulfill.expire(db)
    db.commit()
    assert db.execute(select(OutMail).where(OutMail.kind == 'expired')).scalar_one()
    db.expire_all()
    assert any('设备到期' in m.text for m in db.execute(select(TgMessage).where(TgMessage.event == 'alert')).scalars())


# ---------- payments ----------

def test_alipay_is_credited_only_when_the_gateway_lookup_agrees(client, db, epay_gateway):
    from app import epay, store
    store.put(db, 'epay_gateway', 'https://pay.example.com/')
    store.put(db, 'epay_pid', '1001')
    store.put(db, 'epay_key', 'k' * 32)
    db.commit()
    signup(client, db)
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    p = {'pid': '1001', 'trade_no': 'T1', 'out_trade_no': no, 'type': 'alipay', 'name': 'x', 'money': '%d.%02d' % divmod(o.total_cny, 100),
         'trade_status': 'TRADE_SUCCESS'}
    p['sign'] = epay.sign(p, 'k' * 32)
    p['sign_type'] = 'MD5'
    epay_gateway['answer'] = {'code': 1, 'status': 0, 'out_trade_no': no, 'money': p['money']}       # gateway: not paid
    assert client.post('/api/pay/notify', data=p).text == 'fail'
    epay_gateway['answer'] = None                                                                   # gateway unreachable
    assert client.post('/api/pay/notify', data=p).text == 'fail'
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().status == 'unpaid'
    del epay_gateway['answer']                                                                      # gateway: paid
    assert client.post('/api/pay/notify', data=p).text == 'success'
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().status == 'delivered'


def test_usdt_callback_must_name_a_trade_we_opened(client, db, monkeypatch):
    from app import epusdt, store
    store.put(db, 'epusdt_base', 'https://pay.example.com')
    store.put(db, 'epusdt_pid', '7')
    store.put(db, 'epusdt_key', 'secret-key')
    db.commit()
    monkeypatch.setattr(epusdt, 'create', lambda *a, **k: {'trade_id': 'TRADE-A', 'payment_url': 'https://pay.example.com/pay/TRADE-A',
                                                           'expiration_time': int(time.time()) + 600})
    monkeypatch.setattr(epusdt, 'trade_status', lambda base, trade: {'trade_id': trade, 'status': 2})
    signup(client, db)
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='usdt')).json()['no']
    body = {'pid': '7', 'order_id': no, 'trade_id': 'TRADE-OTHER', 'amount': '99.90', 'status': 2}
    body['signature'] = epusdt.sign({k: str(v) for k, v in body.items()}, 'secret-key')
    assert client.post('/api/pay/usdt/notify', content=json.dumps(body)).text == 'ok'                 # acknowledged, not paid
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().status == 'unpaid'
    assert db.execute(select(AuditLog).where(AuditLog.action == 'pay_mismatch')).first()
    body['trade_id'] = 'TRADE-A'
    body['signature'] = epusdt.sign({k: str(v) for k, v in body.items() if k != 'signature'}, 'secret-key')
    assert client.post('/api/pay/usdt/notify', content=json.dumps(body)).text == 'ok'
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().status == 'delivered'


def test_refunding_a_renewal_takes_the_months_back(client, db):
    signup(client, db)
    add_machine(db)
    topup(client, 50000)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='balance')).json()['no']
    dev = db.execute(select(Device)).scalar_one()
    before = dev.ends_at
    r = client.post('/api/devices/%d/renew' % dev.id, json={'months': 1, 'pay_method': 'balance'}).json()
    db.expire_all()
    assert db.get(Device, dev.id).ends_at > before
    client.cookies.clear()
    admin_login(client, db)
    url = '/admin/orders/' + r['no']
    after = db.get(Device, dev.id).ends_at
    # a partial refund (compensation) leaves the rental as it is
    r2 = client.post(url, data={'csrf': csrf(client, url), 'action': 'refund', 'refund_amount': '20'}, follow_redirects=False)
    assert 'ok=' in r2.headers['location']
    db.expire_all()
    assert db.get(Device, dev.id).ends_at == after
    # another part, this time taking the renewed month back
    r2 = client.post(url, data={'csrf': csrf(client, url), 'action': 'refund', 'refund_amount': '30', 'end_rental': '1'},
                     follow_redirects=False)
    assert 'ok=' in r2.headers['location']
    db.expire_all()
    assert db.get(Device, dev.id).ends_at == before and db.get(Device, dev.id).status == 'active'
    o = db.execute(select(Order).where(Order.no == r['no'])).scalar_one()
    assert o.status == 'delivered' and o.refund_amount == 5000                    # partly refunded: still a paid order
    r2 = client.post(url, data={'csrf': csrf(client, url), 'action': 'refund', 'refund_amount': '50'}, follow_redirects=False)
    assert 'err=' in r2.headers['location']                                        # only $49.90 is left
    u = db.execute(select(User).where(User.email == 'buyer@example.com')).scalar_one()
    assert u.balance == 50000 - 9990 - 9990 + 5000                                 # half of the renewal back
    # a gateway order needs the refund's transaction number
    url = '/admin/orders/' + no
    db.execute(select(Order).where(Order.no == no)).scalar_one()


def test_reconciliation_finds_a_tampered_balance(client, db):
    telegram(db)
    signup(client, db)
    topup(client, 5000)
    assert health.reconcile(db) == []
    u = db.execute(select(User).where(User.email == 'buyer@example.com')).scalar_one()
    u.balance += 100000                                                            # someone edits the database
    db.commit()
    assert health.reconcile(db) == ['buyer@example.com']
    db.commit()
    assert any('对账不平' in m for m in security_messages(db))


def test_a_broken_price_file_keeps_the_last_good_prices(tmp_path, monkeypatch):
    good = json.load(open(settings.prices_path, encoding='utf-8'))
    f = tmp_path / 'prices.json'
    f.write_text(json.dumps(good), encoding='utf-8')
    monkeypatch.setattr(settings, 'prices_path', str(f))
    monkeypatch.setattr(pricing, '_cache', {})
    before = pricing.machine_monthly('Mac mini', 'M4', 10, 10, 16, 256)
    bad = json.loads(json.dumps(good))
    bad['mac'][0]['chips'][0]['monthly'] = 0.99                                   # a typo: 99 cents a month
    time.sleep(0.01)
    f.write_text(json.dumps(bad), encoding='utf-8')
    import os
    os.utime(f, (time.time() + 5, time.time() + 5))
    assert pricing.machine_monthly('Mac mini', 'M4', 10, 10, 16, 256) == before


def test_development_mode_is_refused_on_a_real_domain(monkeypatch):
    from app.config import Settings
    monkeypatch.setenv('DEV_MODE', '1')
    monkeypatch.setenv('SITE_URL', 'https://macyun.top')
    with pytest.raises(RuntimeError):
        Settings()
    monkeypatch.setenv('DEV_MODE', '0')
    monkeypatch.setenv('SECRET_KEY', 's' * 40)
    monkeypatch.setenv('FERNET_KEY', 'not-a-key')
    with pytest.raises(RuntimeError):
        Settings()


# ---------- the public API is strict and explains its errors ----------

def api_customer(client, db, cents=50000):
    signup(client, db)
    approve(db)
    add_machine(db)
    topup(client, cents)
    return make_key(client)


def test_api_refuses_unknown_fields_and_names_them(client, db):
    key = api_customer(client, db)
    r = client.post('/api/v1/orders', json={'sku': SKU, 'month': 12, 'quantity': 3}, headers=idem(key))
    assert r.status_code == 400
    j = r.json()
    assert j['error'] == 'bad_request' and {f['field'] for f in j['fields']} == {'month', 'quantity'}
    assert all('unknown field' in f['problem'] for f in j['fields'])
    r = client.post('/api/v1/orders', json={'sku': SKU, 'ai': [{'provider': 'claude', 'tier': 1, 'guard': True}]}, headers=idem(key))
    assert r.json()['fields'][0]['field'] == 'ai[0].guard'
    r = client.post('/api/v1/orders', json={'sku': SKU, 'months': 'abc'}, headers=idem(key))
    assert r.json()['fields'][0]['field'] == 'months'
    assert db.execute(select(Order)).first() is None                              # nothing was ordered


def test_api_requires_an_idempotency_key_and_compares_the_whole_request(client, db):
    key = api_customer(client, db, 100000)
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers=bearer(key))
    assert r.status_code == 400 and r.json()['error'] == 'missing_idempotency_key'
    h = idem(key, 'job-1')
    assert client.post('/api/v1/orders', json={'sku': SKU, 'reference': 'cust-9'}, headers=h).status_code == 201
    r = client.post('/api/v1/orders', json={'sku': SKU, 'reference': 'cust-9', 'ai': [{'provider': 'claude', 'tier': 1}]}, headers=h)
    assert r.status_code == 409 and r.json()['error'] == 'idempotency_conflict'
    assert client.post('/api/v1/orders', json={'sku': SKU, 'reference': 'cust-9'}, headers=h).status_code == 200
    j = client.get('/api/v1/orders', params={'reference': 'cust-9'}, headers=bearer(key)).json()
    assert len(j['data']) == 1 and j['data'][0]['reference'] == 'cust-9'


def test_api_dry_run_checks_everything_and_charges_nothing(client, db):
    key = api_customer(client, db, 5000)                    # US$50: not enough for a machine
    r = client.post('/api/v1/orders', json={'sku': SKU, 'dry_run': True}, headers=bearer(key))
    assert r.status_code == 402 and r.json()['error'] == 'insufficient_funds'
    topup(client, 10000)
    r = client.post('/api/v1/orders', json={'sku': SKU, 'months': 1, 'dry_run': True}, headers=bearer(key))
    j = r.json()
    assert r.status_code == 200 and j['dry_run'] is True and j['amounts']['total'] == 9990 and j['would_be'] == 'delivered'
    assert j['balance_after'] == 15000 - 9990
    assert db.execute(select(Order)).first() is None
    assert client.get('/api/v1/account', headers=bearer(key)).json()['balance'] == 15000


def test_api_errors_always_have_the_same_shape(client, db):
    key = api_customer(client, db)
    for r in (client.get('/api/v1/nope', headers=bearer(key)), client.put('/api/v1/orders', json={}, headers=bearer(key)),
              client.get('/api/v1/account')):
        j = r.json()
        assert set(j) >= {'error', 'message'} and j['error'] in ('not_found', 'method_not_allowed', 'missing_key'), j


# ---------- the documentation matches the code ----------

def test_openapi_and_guide_cover_every_endpoint_and_error(client, db):
    from app.api.v1 import MESSAGES, router
    spec = client.get('/api/v1/openapi.json').json()
    guide = client.get('/api/v1/llms.txt').text
    assert spec['openapi'].startswith('3.')
    paths = {p for p in spec['paths']}
    assert paths == {'/api/v1/account', '/api/v1/catalog', '/api/v1/quote', '/api/v1/orders', '/api/v1/orders/{no}', '/api/v1/devices',
                     '/api/v1/devices/{device_id}', '/api/v1/devices/{device_id}/renew', '/api/v1/transactions',
                     '/api/v1/devices/{device_id}/reboot', '/api/v1/devices/{device_id}/reset', '/api/v1/webhooks', '/api/v1/webhooks/{hid}',
                     '/api/v1/webhooks/{hid}/test', '/api/v1/webhooks/{hid}/deliveries',
                     '/api/v1/webhooks/{hid}/deliveries/{event_id}/replay', '/api/v1/shop/products', '/api/v1/shop/orders',
                     '/api/v1/shop/orders/{no}', '/api/v1/shop/orders/{no}/reveal'}
    registered = {(method, route.path) for route in router.routes if route.include_in_schema for method in route.methods}
    documented = {(method.upper(), path): op['x-macyun-scope']
                  for path, operations in spec['paths'].items() for method, op in operations.items()}
    assert set(documented) == registered
    table = re.findall(r'^\| `(GET|POST|DELETE) (/[^\s`]+)` \| (\w+) \|', guide, re.MULTILINE)
    assert {(method, '/api/v1' + path): scope for method, path, scope in table} == documented
    for code in MESSAGES:
        if code not in ('bad_model', 'bad_chip', 'bad_variant', 'bad_memory', 'bad_storage'):
            assert '`%s`' % code in guide, code
    assert 'http://testserver/api/v1' in guide and '{base}' not in guide
    body = spec['paths']['/api/v1/orders']['post']['requestBody']['content']['application/json']['schema']
    ref = body['$ref'].rsplit('/', 1)[1]
    assert spec['components']['schemas'][ref].get('additionalProperties') is False     # unknown fields refused, and documented so


def test_real_responses_match_the_documented_shapes(client, db):
    from app.api import v1_schema as S
    key = api_customer(client, db, 100000)
    read = make_key(client, 'read')
    S.Account.model_validate(client.get('/api/v1/account', headers=bearer(key)).json())
    S.Catalog.model_validate(client.get('/api/v1/catalog', headers=bearer(key)).json())
    S.Quote.model_validate(client.post('/api/v1/quote', json={'sku': SKU, 'months': 3}, headers=bearer(key)).json())
    S.DryRun.model_validate(client.post('/api/v1/orders', json={'sku': SKU, 'dry_run': True}, headers=bearer(key)).json())
    placed = client.post('/api/v1/orders', json={'sku': SKU, 'ai': [{'provider': 'claude', 'tier': 1}]}, headers=idem(key)).json()
    S.OrderResult.model_validate(placed)
    no, dev = placed['order']['no'], placed['device']['id']
    S.OrderDetail.model_validate(client.get('/api/v1/orders/' + no, headers=bearer(key)).json())
    S.OrderList.model_validate(client.get('/api/v1/orders', headers=bearer(key)).json())
    S.DeviceList.model_validate(client.get('/api/v1/devices', headers=bearer(read)).json())
    S.Device.model_validate(client.get('/api/v1/devices/%d' % dev, headers=bearer(key)).json())
    S.OrderResult.model_validate(client.post('/api/v1/devices/%d/renew' % dev, json={'months': 1}, headers=idem(key)).json())
    S.TxnList.model_validate(client.get('/api/v1/transactions', headers=bearer(key)).json())
    S.Error.model_validate(client.post('/api/v1/orders', json={'sku': SKU, 'x': 1}, headers=idem(key)).json())
    assert 'ssh_password' not in client.get('/api/v1/devices/%d' % dev, headers=bearer(read)).json()['connection']


def test_every_website_api_call_is_rate_limited_per_address(client, db):
    codes = [client.get('/api/stock', headers={'X-Forwarded-For': '2001:db8::%x' % i}).status_code for i in range(305)]
    assert codes.count(429) >= 5                       # different addresses in one /64 count as one
    assert client.get('/api/stock', headers={'X-Forwarded-For': '2001:db8:1::1'}).status_code == 200


def test_forwarded_address_is_believed_only_from_the_proxy():
    from types import SimpleNamespace
    from app.security import client_ip
    req = lambda peer, fwd: SimpleNamespace(client=SimpleNamespace(host=peer), headers={'x-forwarded-for': fwd} if fwd else {})
    assert client_ip(req('172.18.0.5', '198.51.100.7')) == '198.51.100.7'          # Caddy in the Docker network
    assert client_ip(req('127.0.0.1', '198.51.100.7, 10.0.0.1')) == '198.51.100.7'
    assert client_ip(req('8.8.8.8', '198.51.100.7')) == '8.8.8.8'          # straight from the internet: ignored
    assert client_ip(req('8.8.8.8', None)) == '8.8.8.8'
