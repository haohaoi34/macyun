"""Operations tools: the bot check, outages, self-service restart / reset, receipts, the price editor,
spare machines and stock forecast, reseller webhooks, CSV reports, health and log shipping."""
import hashlib
import hmac
import json
import re
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app import captcha, fleet, monitor, net, pricing, stock, store, webhooks
from app.models import (AuditLog, Device, Invoice, Machine, MachineJob, Order, OutMail, User, Webhook, WebhookDelivery, now)
from test_api_v1 import bearer, make_key, topup
from test_features import as_admin, buyer, post
from test_fleet import beat, job_in, provisioned_machine, report
from test_flow import M4, add_machine, signup
from test_hardening import approve


def post_from(client, page, url, **data):
    """A back-office form on `page` that posts to `url`."""
    from test_flow import csrf
    r = client.post(url, data=dict(data, csrf=csrf(client, page)), follow_redirects=False)
    return r.headers.get('location', '')


def rented_agent_machine(client, db):
    """A Mac with the agent, rented by buyer@example.com: (machine, token, device)."""
    m, token = provisioned_machine(client, db)
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    assert client.post('/api/dev/pay/' + no).json()['status'] == 'delivered'
    db.expire_all()
    d = db.execute(select(Device)).scalar_one()
    assert d.machine_id == m.id
    return db.get(Machine, m.id), token, d


def go_offline(db, m, minutes):
    m.agent_seen_at = now() - timedelta(minutes=minutes)
    db.commit()
    fleet.maintenance(db)
    db.commit()


# ---------- Cloudflare Turnstile ----------

def turnstile_on(db):
    store.put(db, 'turnstile_on', '1')
    store.put(db, 'turnstile_site_key', '0x4AAAAAAAtest')
    store.put(db, 'turnstile_secret', '0x4AAAAAAAsecret')
    db.commit()


def test_bot_check_guards_codes_login_and_colocation(client, db, monkeypatch):
    assert client.get('/api/config').json()['turnstile'] is None
    turnstile_on(db)
    assert client.get('/api/config').json()['turnstile'] == '0x4AAAAAAAtest'
    asked = []

    def verify(method, url, form=None, **kw):
        asked.append(form)
        return {'success': form['response'] == 'good-token', 'action': 'login'}
    monkeypatch.setattr(net, 'fetch_json', verify)
    r = client.post('/api/auth/code', json={'email': 'a@example.com', 'purpose': 'register'})
    assert r.status_code == 400 and r.json()['error'] == 'captcha_failed' and not asked     # no token: Cloudflare not even asked
    r = client.post('/api/auth/login', json={'email': 'a@example.com', 'password': 'x', 'captcha': 'bad'})
    assert r.json()['error'] == 'captcha_failed' and asked[-1]['secret'] == '0x4AAAAAAAsecret'
    r = client.post('/api/auth/login', json={'email': 'a@example.com', 'password': 'x', 'captcha': 'good-token'})
    assert r.status_code == 401 and r.json()['error'] == 'bad_login'                          # past the check
    r = client.post('/api/hosting', json={'device_type': 'Mac mini', 'email': 'h@example.com', 'captcha': ''})
    assert r.json()['error'] == 'captcha_failed'


def test_bot_check_lets_people_in_when_cloudflare_is_down(client, db, monkeypatch):
    turnstile_on(db)

    def down(*a, **kw):
        raise net.NetError('timeout')
    monkeypatch.setattr(net, 'fetch_json', down)
    r = client.post('/api/auth/login', json={'email': 'a@example.com', 'password': 'x', 'captcha': 'whatever'})
    assert r.json()['error'] == 'bad_login'
    monkeypatch.setattr(net, 'fetch_json', lambda *a, **kw: {'success': False, 'error-codes': ['invalid-input-secret']})
    assert client.post('/api/auth/login', json={'email': 'a@example.com', 'password': 'x', 'captcha': 't'}).json()['error'] == 'bad_login'


def test_production_turnstile_defers_on_outage_and_checks_intended_form(client, db, monkeypatch):
    from app.config import settings

    turnstile_on(db)
    monkeypatch.setattr(settings, 'dev_mode', False)
    monkeypatch.setattr(settings, 'site_url', 'https://macyun.example')
    payload = {'email': 'new@example.com', 'purpose': 'register', 'captcha': 'provider-test-fixture'}
    provider = {'success': False, 'error-codes': ['internal-error']}
    monkeypatch.setattr(net, 'fetch_json', lambda *args, **kwargs: provider)
    response = client.post('/api/auth/code', json=payload)
    assert response.status_code == 503 and response.headers['Retry-After'] == '60'
    assert db.execute(select(OutMail)).first() is None

    provider = {'success': True, 'hostname': 'macyun.example', 'action': 'login'}
    rejected = client.post('/api/auth/code', json=payload)
    assert rejected.status_code == 400 and rejected.json()['error'] == 'captcha_failed'
    provider = {'success': True, 'hostname': 'macyun.example', 'action': 'code'}
    assert client.post('/api/auth/code', json=payload).status_code == 200
    limited = client.post('/api/auth/code', json=payload)
    assert limited.status_code == 429 and limited.json()['error'] == 'too_many'
    assert 1 <= int(limited.headers['Retry-After']) <= 60
    assert db.execute(select(func.count()).select_from(OutMail)).scalar_one() == 1


# ---------- outages ----------

def test_outages_do_not_change_the_rental(client, db):
    """Outage compensation was removed (2026-12): a Mac that was offline gets no extra time by itself, the customer
    gets no mail and no webhook. Support extends a rental by hand on the device page (调整到期时间) when it is due."""
    m, token, d = rented_agent_machine(client, db)
    ends = d.ends_at
    go_offline(db, m, 180)
    assert 'offline' in db.get(Machine, m.id).alerts
    beat(client, token)
    db.expire_all()
    assert 'offline' not in (db.get(Machine, m.id).alerts or {})
    assert db.get(Device, d.id).ends_at == ends
    assert db.execute(select(OutMail).where(OutMail.kind == 'compensated')).first() is None
    assert 'device.compensated' not in webhooks.EVENTS
    assert 'compensations' not in client.get('/api/devices').json()['devices'][0]['self']


# ---------- restart and reset ----------

def test_customer_restarts_and_resets_their_mac(client, db):
    m, token, d = rented_agent_machine(client, db)
    assert client.get('/api/devices').json()['devices'][0]['self']['reboot'] is None
    assert client.post('/api/devices/%d/reset' % d.id, json={'password': 'wrong'}).json()['error'] == 'bad_password'
    r = client.post('/api/devices/%d/reset' % d.id, json={'password': 'goodpass123'})
    assert r.status_code == 200, r.text
    assert r.json()['self']['job']['kind'] == 'reset'
    assert client.post('/api/devices/%d/reboot' % d.id).json()['error'] == 'job_running'
    jid, kind, args = job_in(beat(client, token))
    assert kind == 'reset' and args['tenant'] == 'mac'
    report(client, token, jid, stage='partial', tenant_user='mac', tenant_password='Brand-New-Pw-9')
    report(client, token, jid, uu_id='123456789', uu_code='NEWUUCODE99', access='open', msg='重置完成，远程已开放')
    db.expire_all()
    dev = client.get('/api/devices').json()['devices'][0]
    assert dev['access']['ssh_password'] == 'Brand-New-Pw-9' and dev['self']['job']['status'] == 'done'
    assert db.execute(select(OutMail).where(OutMail.kind == 'reset')).scalar_one().to == 'buyer@example.com'
    # someone else's device is not found; a device without the agent cannot do it
    signup(client, db, email='other@example.com')
    assert client.post('/api/devices/%d/reboot' % d.id).status_code == 404


def test_offline_or_manual_macs_cannot_be_restarted(client, db):
    m, token, d = rented_agent_machine(client, db)
    m.agent_seen_at = now() - timedelta(minutes=30)
    db.commit()
    assert client.post('/api/devices/%d/reboot' % d.id).json()['error'] == 'machine_offline'
    m.agent_version = '1.1.0'
    m.agent_seen_at = now()
    db.commit()
    assert client.post('/api/devices/%d/reset' % d.id, json={'password': 'goodpass123'}).json()['error'] == 'agent_old'
    m.agent_token = None
    db.commit()
    assert client.post('/api/devices/%d/reboot' % d.id).json()['error'] == 'no_agent'


def test_api_restart_and_reset_need_a_trade_key_and_confirmation(client, db):
    m, token, d = rented_agent_machine(client, db)
    approve(db)
    key = make_key(client)
    read = make_key(client, 'read')
    assert client.post('/api/v1/devices/%d/reboot' % d.id, headers=bearer(read)).json()['error'] == 'insufficient_scope'
    assert client.post('/api/v1/devices/%d/reset' % d.id, json={}, headers=bearer(key)).json()['error'] == 'confirm_required'
    r = client.post('/api/v1/devices/%d/reset' % d.id, json={'confirm': 'erase'}, headers=bearer(key))
    assert r.status_code == 200 and r.json()['ok'] is True


# ---------- receipts ----------

def test_paid_orders_and_topups_get_numbered_receipts(client, db):
    signup(client, db, lang='fr')
    add_machine(db)
    r = client.patch('/api/me', json={'billing': {'name': 'Jeanne Martin', 'company': 'Atelier <Bleu>', 'tax_id': 'FR12345678901',
                                                  'address': '1 rue de Paris\n75001 Paris'}})
    assert r.json()['billing']['company'] == 'Atelier <Bleu>'
    no = client.post('/api/orders', json=dict(M4, months=3, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    topup(client, 5000)
    year = now().year
    inv = client.get('/api/invoices').json()['invoices']
    assert [i['no'] for i in inv] == ['MY-%d-000002' % year, 'MY-%d-000001' % year]
    assert inv[1]['order_no'] == no and inv[0]['kind'] == 'topup' and inv[0]['amount'] == 5000
    page = client.get('/api/invoices/MY-%d-000001' % year)
    assert page.status_code == 200 and "script-src 'sha256-" in page.headers['content-security-policy']
    t = page.text
    assert 'Reçu' in t and 'Atelier &lt;Bleu&gt;' in t and 'FR12345678901' in t and 'Location de Mac' in t and '3 mois' in t
    assert 'Alipay' in t and 'Atelier <Bleu>' not in t
    assert '本收据是付款凭证' in client.get('/api/invoices/MY-%d-000001?lang=zh-CN' % year).text
    # a refund shows on the receipt; another customer cannot open it
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    o.refund_amount = 1000
    db.commit()
    assert 'Remboursé' in client.get('/api/invoices/MY-%d-000001' % year).text
    signup(client, db, email='other@example.com')
    assert client.get('/api/invoices/MY-%d-000001' % year).status_code == 404


def test_free_orders_get_no_receipt(client, db):
    signup(client, db)
    u = buyer(db)
    m = add_machine(db)
    from app import fulfill
    admin = User(email='a@x.test', password_hash='x', role='admin')
    db.add(admin)
    db.commit()
    fulfill.give_machine(db, u, m, 1, 'free', 'gift', admin)
    db.commit()
    assert db.execute(select(Invoice)).first() is None


def test_receipt_numbers_have_no_gaps(db):
    from app import receipts
    assert [receipts.next_no(db, 2031) for _ in range(3)] == ['MY-2031-000001', 'MY-2031-000002', 'MY-2031-000003']
    assert receipts.next_no(db, 2032) == 'MY-2032-000001'


def test_every_language_renders_a_receipt(client, db):
    from app import mailer, receipts
    signup(client, db)
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=12, ai={'claude': {'tier': 1, 'guard': True}}, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    db.expire_all()
    inv = db.execute(select(Invoice)).scalar_one()
    for lang in mailer.LANGS:
        html = receipts.render(inv, lang)
        assert inv.no in html and receipts.S[lang]['title'] in html and receipts.term(lang, 12) in html


# ---------- prices ----------

def test_price_editor_changes_prices_everywhere_and_can_go_back(client, db):
    signup(client, db)
    before = client.post('/api/quote', json=dict(M4, months=1)).json()['machine_monthly']
    as_admin(client, db)
    page = client.get('/admin/prices').text
    assert 'name="monthly_0_0"' in page
    form = {}
    import re
    for name, value in re.findall(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"', page):
        form[name] = value
    for name in re.findall(r'<input[^>]*name="(monthly_\d+_\d+)"', page):
        form.setdefault(name, '')
    form['monthly_0_0'] = '120'
    form.pop('csrf', None)
    form.pop('action', None)
    loc = post(client, '/admin/prices', action='form', **{k: v for k, v in form.items() if k not in ('otp', 'raw')})
    assert 'ok=' in loc, loc
    pricing.forget()
    assert client.get('/api/prices').json()['mac'][0]['chips'][0]['base'] == 12000
    assert client.post('/api/quote', json=dict(M4, months=1)).json()['machine_monthly'] == 12000 != before
    assert db.execute(select(AuditLog).where(AuditLog.action == 'prices_edit')).scalar_one().detail.startswith('mac[0].chips[0].monthly')
    bad = post(client, '/admin/prices', action='json', raw='{"divisor": 0}')
    assert 'err=' in bad
    assert 'ok=' in post(client, '/admin/prices', action='reset')
    pricing.forget()
    assert client.post('/api/quote', json=dict(M4, months=1)).json()['machine_monthly'] == before


# ---------- spare machines and stock ----------

def test_spare_machines_are_not_sold_but_can_replace_a_broken_one(client, db):
    signup(client, db)
    a = add_machine(db, label='A')
    spare = add_machine(db, label='SPARE')
    as_admin(client, db)
    assert 'ok=' in post_from(client, '/admin/stock', '/admin/machines/%d/spare' % spare.id, spare='1')
    db.expire_all()
    assert db.get(Machine, spare.id).spare
    client.cookies.clear()
    client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'})
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    no2 = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    assert client.post('/api/dev/pay/' + no2).json()['status'] == 'preorder'       # the spare is not sold
    db.expire_all()
    assert db.get(Machine, a.id).status == 'rented' and db.get(Machine, spare.id).status == 'available'
    client.cookies.clear()
    client.post('/admin/login', data={'email': 'boss@minibay.test', 'password': 'adminpass1'}, follow_redirects=False)
    d = db.execute(select(Device).where(Device.machine_id == a.id)).scalar_one()
    assert '【备用机】SPARE' in client.get('/admin/devices/%d' % d.id).text
    fc = stock.forecast(db)['rows'][0]
    assert fc['spares'] == 1 and fc['rented'] == 1 and fc['waiting'] == 1 and fc['stock'] == 0 and fc['buy'] >= 1
    assert stock.alert_low(db) == 1 and stock.alert_low(db) == 0                  # once a day
    assert '库存预测' in client.get('/admin/stock').text


# ---------- webhooks ----------

@pytest.fixture
def hook_server(monkeypatch):
    """Webhook deliveries go here instead of the network."""
    got = []
    monkeypatch.setattr(webhooks, 'resolve', lambda host, port: '93.184.216.34')

    def fake_post(url, secret, body, event, event_id):
        got.append({'url': url, 'secret': secret, 'body': body, 'event': event, 'id': event_id, 'sig': webhooks.sign(secret, body, 1700000000)})
        return (500, 'HTTP 500') if 'fail' in url else (200, None)
    monkeypatch.setattr(webhooks, 'post', fake_post)
    return got


def test_webhooks_are_signed_queued_with_the_change_and_retried(client, db, hook_server):
    signup(client, db)
    add_machine(db)
    r = client.post('/api/webhooks', json={'url': 'https://hooks.example.com/macyun', 'events': [], 'password': 'goodpass123'})
    assert r.json()['error'] == 'api_not_approved'
    approve(db)
    r = client.post('/api/webhooks', json={'url': 'https://hooks.example.com/macyun', 'events': ['device.ready', 'order.paid'],
                                           'password': 'goodpass123'})
    assert r.status_code == 200, r.text
    secret = r.json()['secret']
    assert secret.startswith('whsec_') and 'secret' not in client.get('/api/webhooks').json()['webhooks'][0]
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    db.expire_all()
    events = [d.event for d in db.execute(select(WebhookDelivery).order_by(WebhookDelivery.id)).scalars()]
    assert events == ['device.ready', 'order.paid']
    assert webhooks.deliver(db) == 2
    db.commit()
    assert sorted(g['event'] for g in hook_server) == ['device.ready', 'order.paid']
    g = next(g for g in hook_server if g['event'] == 'device.ready')
    body = json.loads(g['body'])
    assert body['type'] == 'device.ready' and body['data']['device']['connection'] is None and 'ssh-secret' not in g['body'].decode()
    assert g['sig'] == 't=1700000000,v1=' + hmac.new(secret.encode(), b'1700000000.' + g['body'], hashlib.sha256).hexdigest()
    # failures are retried later, then given up; the endpoint is switched off after 50 in a row
    w = db.execute(select(Webhook)).scalar_one()
    w.url = 'https://fail.example.com/x'
    db.commit()
    webhooks.test(db, w)
    db.commit()
    webhooks.deliver(db)
    db.commit()
    x = db.execute(select(WebhookDelivery).where(WebhookDelivery.event == 'ping')).scalar_one()
    assert x.status == 'queued' and x.attempts == 1 and x.next_at > now() + timedelta(seconds=50)
    w = db.execute(select(Webhook)).scalar_one()
    w.fails = webhooks.DISABLE_AFTER - 1
    x.next_at = now()
    db.commit()
    webhooks.deliver(db)
    db.commit()
    db.expire_all()
    assert db.execute(select(Webhook)).scalar_one().enabled is False


def test_webhook_urls_must_be_public_https(db, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, 'dev_mode', False)
    import socket
    monkeypatch.setattr(socket, 'getaddrinfo', lambda host, port, **kw: [(2, 1, 6, '', ('10.0.0.5', port))])
    for url, code in (('http://example.com/x', 'webhook_https_only'), ('https://user:pw@example.com/x', 'webhook_bad_url'),
                      ('https://[example.com', 'webhook_bad_url'),
                      ('https://internal.example.com/x', 'webhook_private_address')):
        with pytest.raises(webhooks.WebhookError) as e:
            webhooks.check_url(url)
        assert str(e.value) == code
    monkeypatch.setattr(socket, 'getaddrinfo', lambda host, port, **kw: [(10, 1, 6, '', ('::ffff:127.0.0.1', port, 0, 0))])
    with pytest.raises(webhooks.WebhookError):
        webhooks.check_url('https://sneaky.example.com/x')
    monkeypatch.setattr(socket, 'getaddrinfo', lambda host, port, **kw: [(2, 1, 6, '', ('93.184.216.34', port))])
    assert webhooks.check_url('https://hooks.example.com/x') == 'https://hooks.example.com/x'


def test_webhook_waits_for_a_usable_signing_key(client, db, hook_server):
    signup(client, db)
    w, secret = webhooks.create(db, approve(db), 'https://hooks.example.com/order', [])
    sealed = w.secret
    w.secret = ''
    event_id = webhooks.test(db, w)
    db.commit()
    assert webhooks.deliver(db) == 1 and not hook_server
    delivery = db.scalar(select(WebhookDelivery).where(WebhookDelivery.event_id == event_id))
    assert (delivery.status, delivery.error, delivery.attempts) == ('queued', 'signing secret unavailable', 1)
    w.secret, delivery.next_at = sealed, now()
    db.commit()
    assert webhooks.deliver(db) == 1 and hook_server[0]['secret'] == secret


def test_webhook_transport_encodes_an_international_callback_path(monkeypatch, client):
    from unittest.mock import Mock

    conn = Mock()
    conn.getresponse.return_value.status = 204
    monkeypatch.setattr(webhooks, 'resolve', lambda host, port: '93.184.216.34')
    monkeypatch.setattr(webhooks, '_Pinned', lambda *args: conn)
    assert webhooks.post('https://hooks.example.com/收件?标签=a%20b', 'test', b'{}', 'ping', 'test') == (204, None)
    assert conn.request.call_args.args == ('POST', '/%E6%94%B6%E4%BB%B6?%E6%A0%87%E7%AD%BE=a%20b')
    sent = conn.request.call_args.kwargs['headers']
    params = client.get('/api/v1/openapi.json').json()['webhooks']['ping']['post']['parameters']
    assert {p['name'] for p in params if p['required']} == {name for name in sent if name.startswith('Macyun-')}
    pattern = next(p['schema']['pattern'] for p in params if p['name'] == 'Macyun-Signature')
    assert re.fullmatch(pattern, sent['Macyun-Signature'])


def test_openapi_webhook_contract_matches_sender(client, db, hook_server):
    from fastapi.openapi.models import OpenAPI
    from app import fulfill
    from app.api import v1_schema
    from test_api_v1 import SKU, idem
    from test_cards import product, stock
    from test_flow import admin_login, csrf
    from test_hardening import api_customer

    spec = client.get('/api/v1/openapi.json').json()
    OpenAPI.model_validate(spec)
    hooks = spec['webhooks']
    schemas = spec['components']['schemas']
    assert set(hooks) == set(webhooks.EVENTS) | {'ping'}
    for event, item in hooks.items():
        operation = item['post']
        body = operation['requestBody']['content']['application/json']['schema']
        assert body['properties']['type']['const'] == event
        assert set(body['required']) == {'id', 'type', 'created_at', 'data'}
        assert body['properties']['event_id']['type'] == 'string'
        assert operation['security'] == [{'webhookSignature': []}]
    assert schemas['WebhookDevice']['properties']['connection']['type'] == 'null'
    assert 'connection' in schemas['WebhookDevice']['required']

    key = api_customer(client, db)
    hook = client.post('/api/v1/webhooks', headers=bearer(key), json={'url': 'https://hooks.example.com/all'}).json()
    client.post('/api/v1/webhooks/%d/test' % hook['id'], headers=bearer(key)).raise_for_status()
    placed = client.post('/api/v1/orders', headers=idem(key), json={'sku': SKU}).json()
    _, sku = product(db)
    stock(db, sku, 'TEST-CODE')
    client.post('/api/v1/shop/orders', headers=idem(key), json={'sku_id': sku.id, 'max_total': sku.price}).raise_for_status()
    device = db.get(Device, placed['device']['id'])
    device.ends_at = now() + timedelta(days=2)
    db.commit()
    assert fulfill.remind_expiring(db) == 1
    db.commit()
    client.post('/api/auth/logout')
    admin_login(client, db)
    path = '/admin/orders/' + placed['order']['no']
    client.post(path, data={'csrf': csrf(client, path), 'action': 'refund', 'refund_amount': '1'})
    rows = list(db.scalars(select(WebhookDelivery)))
    assert {r.event for r in rows} == {'ping', 'device.ready', 'device.expiring', 'order.paid', 'shop_order.delivered', 'order.refunded'}
    for row in rows:
        payload = json.loads(row.payload)
        body = hooks[row.event]['post']['requestBody']['content']['application/json']['schema']
        assert payload['type'] == row.event and payload['id'] == row.event_id and payload['event_id']
        assert set(body['required']) <= payload.keys()
        data_name = body['properties']['data']['$ref'].split('/')[-1]
        assert data_name in schemas
        getattr(v1_schema, data_name).model_validate(payload['data'])


def test_webhooks_through_the_api(client, db, hook_server):
    from test_hardening import api_customer
    key = api_customer(client, db)
    r = client.post('/api/v1/webhooks', json={'url': 'https://hooks.example.com/a', 'events': ['device.ready', 'nope']}, headers=bearer(key))
    assert r.status_code == 400 and r.json()['error'] == 'webhook_bad_event'
    r = client.post('/api/v1/webhooks', json={'url': 'https://hooks.example.com/a', 'events': ['device.ready']}, headers=bearer(key))
    assert r.status_code == 201 and r.json()['events'] == ['device.ready'] and r.json()['secret'].startswith('whsec_')
    hid = r.json()['id']
    assert client.get('/api/v1/webhooks', headers=bearer(key)).json()['data'][0]['id'] == hid
    assert client.post('/api/v1/webhooks/%d/test' % hid, headers=bearer(key)).json()['ok'] is True
    webhooks.deliver(db)
    db.commit()
    assert client.get('/api/v1/webhooks/%d/deliveries' % hid, headers=bearer(key)).json()['data'][0]['status'] == 'sent'
    assert client.delete('/api/v1/webhooks/%d' % hid, headers=bearer(key)).json()['ok'] is True
    assert client.get('/api/v1/webhooks', headers=bearer(key)).json()['data'] == []


def test_webhook_recovery_by_disable_reason():
    hook = Webhook(enabled=False, disabled_reason='后台停用', fails=2)
    assert not webhooks.enable_after_failures(hook)
    assert (hook.enabled, hook.disabled_reason, hook.fails) == (False, '后台停用', 2)
    hook.disabled_reason = 'failed 50 deliveries in a row'
    assert webhooks.enable_after_failures(hook)
    assert (hook.enabled, hook.disabled_reason, hook.fails) == (True, None, 0)


def test_authorised_webhook_replay_preserves_original_delivery(client, db, hook_server):
    from app.api.v1_schema import Delivery
    from test_hardening import api_customer

    key = api_customer(client, db)
    headers = bearer(key)
    response = client.post('/api/v1/webhooks', json={'url': 'https://hooks.example.com/replay'}, headers=headers)
    hook_id = response.json()['id']
    event_id = client.post('/api/v1/webhooks/%d/test' % hook_id, headers=headers).json()['event_id']
    path = '/api/v1/webhooks/%d/deliveries/%s/replay' % (hook_id, event_id)
    db.expire_all()
    row = db.execute(select(WebhookDelivery).where(WebhookDelivery.event_id == event_id)).scalar_one()
    original_body = row.payload.encode()
    row.status = 'failed'
    row.attempts = len(webhooks.RETRY) + 1
    db.commit()

    reply = client.post(path, headers=headers)
    assert reply.status_code == 200, reply.text
    replay = Delivery.model_validate(reply.json())
    assert (replay.id, replay.status, replay.attempts, replay.replays) == (event_id, 'queued', 0, 1)
    assert 'secret' not in reply.json()
    assert client.post(path, headers=headers).json()['error'] == 'webhook_delivery_not_failed'
    webhooks.deliver(db)
    assert len(hook_server) == 1 and hook_server[0]['body'] == original_body
    assert hook_server[0]['id'] == event_id
    db.refresh(row)
    assert (row.status, row.replays) == ('sent', 1)


def test_webhook_business_event_identity_is_shared_across_receivers(client, db, hook_server):
    signup(client, db)
    user = approve(db)
    webhooks.create(db, user, 'https://hooks.example.com/one', ['order.paid'])
    webhooks.create(db, user, 'https://hooks.example.com/two', ['order.paid'])
    assert webhooks.emit(db, user.id, 'order.paid', {'order': {'no': 'demo'}}) == 2
    db.commit()
    assert webhooks.deliver(db) == 2
    payloads = [json.loads(delivery['body']) for delivery in hook_server]
    assert len({event['id'] for event in payloads}) == 2
    assert len({event['event_id'] for event in payloads}) == 1


# ---------- reports, health, monitoring ----------

def test_reports_download_as_safe_csv(client, db):
    signup(client, db)
    add_machine(db)
    client.patch('/api/me', json={'billing': {'company': '=HYPERLINK("http://evil")'}})
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    as_admin(client, db)
    assert '报表导出' in client.get('/admin/reports').text
    for kind in ('orders', 'payments', 'refunds', 'ledger', 'monthly', 'invoices', 'users', 'devices', 'machines'):
        r = client.get('/admin/reports/%s.csv' % kind)
        assert r.status_code == 200 and r.headers['content-type'].startswith('text/csv'), kind
    orders = client.get('/admin/reports/orders.csv').text
    assert no in orders and '99.90' in orders
    users = client.get('/admin/reports/users.csv').text
    assert "'=HYPERLINK" in users
    assert db.execute(select(AuditLog).where(AuditLog.action == 'report_export')).first()


def test_admin_pages_for_operations_render(client, db):
    as_admin(client, db)
    for path in ('/admin/ops', '/admin/prices', '/admin/stock', '/admin/webhooks', '/admin/reports'):
        r = client.get(path)
        assert r.status_code == 200, path
    loc = post(client, '/admin/ops', action='save', turnstile_on='1', turnstile_site_key='0x4AAA', turnstile_secret='0xSECRET',
               stock_alert_days='10', invoice_company='Macyun Ltd',
               heartbeat_url='https://hc-ping.com/abc', log_ship_url='https://in.logs.example.com', log_ship_token='tok')
    assert 'ok=' in loc, loc
    db.expire_all()
    assert store.get(db, 'turnstile_secret') == '0xSECRET' and store.get(db, 'stock_alert_days') == '10'
    assert store.get(db, 'heartbeat_url') == 'https://hc-ping.com/abc' and captcha.enabled(db)
    assert 'hc-ping.com' not in client.get('/admin/ops').text                     # the heartbeat address is never shown again
    assert 'err=' in post(client, '/admin/ops', action='save', stock_alert_days='0')


def test_health_heartbeat_and_log_shipping(client, db, monkeypatch):
    assert client.get('/api/health').json() == {'ok': True}
    sent = []
    monkeypatch.setattr(net, 'fetch', lambda method, url, **kw: sent.append((method, url, kw)) or b'ok')
    store.put(db, 'heartbeat_url', 'https://hc-ping.com/abc')
    db.add(AuditLog(action='settings', detail='rate=7.2'))
    db.commit()
    monitor._state['ping_at'] = 0.0
    assert monitor.ping(db) and sent[-1][:2] == ('GET', 'https://hc-ping.com/abc')
    assert not monitor.ping(db)                                                     # at most every 5 minutes
    store.put(db, 'log_ship_on', '1')
    store.put(db, 'log_ship_url', 'https://in.logs.example.com')
    store.put(db, 'log_ship_token', 'tok')
    db.commit()
    monitor.install()
    monitor._conf.update(at=0.0, audit_id=None)
    import logging
    logging.getLogger('macyun.security').warning('someone did something')
    assert monitor.ship_once() >= 2
    method, url, kw = sent[-1]
    assert url == 'https://in.logs.example.com' and kw['headers'] == {'Authorization': 'Bearer tok'}
    records = kw['json_body']
    assert any(r['logger'] == 'audit' and r['action'] == 'settings' for r in records)
    assert any(r['logger'] == 'macyun.security' and 'someone did something' in r['message'] for r in records)
    assert monitor.ship_once() == 0                                                  # nothing new
    monitor._buffer.q.clear()
