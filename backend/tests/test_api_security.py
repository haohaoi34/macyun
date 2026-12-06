"""Attacks and mistakes against the public API: they must fail cleanly, never charge twice, never leak."""
import threading

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Order, User
from test_api_v1 import SKU, approve, bearer, idem, make_key, topup
from test_flow import M4, add_machine, signup

PRICE = 9990


def setup_trader(client, db, cents=0, credit=0):
    signup(client, db)
    u = approve(db)
    u.credit_limit = credit
    db.commit()
    key = make_key(client)
    if cents:
        topup(client, cents)
    return key


def test_trade_keys_need_the_password(client, db):
    signup(client, db)
    approve(db)
    r = client.post('/api/developer/keys', json={'name': 'x', 'scope': 'trade', 'password': 'wrong'})
    assert r.status_code == 400 and r.json()['error'] == 'bad_password'
    assert client.post('/api/developer/keys', json={'name': 'x', 'scope': 'read'}).status_code == 200
    assert client.post('/api/developer/keys', json={'name': 'x', 'scope': 'admin', 'password': 'goodpass123'}).json()['error'] == 'bad_request'
    assert client.post('/api/developer/keys', json={'name': 'x', 'allowed_ips': '10.0.0.0/8, nonsense'}).json()['error'] == 'bad_ip'
    for _ in range(4):
        assert client.post('/api/developer/keys', json={'name': 'x'}).status_code == 200
    assert client.post('/api/developer/keys', json={'name': 'x'}).json()['error'] == 'too_many_keys'


def test_browser_session_cannot_use_the_api(client, db):
    key = setup_trader(client, db, 20000)
    add_machine(db)
    # signed in, with the site's own header, but no key
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers={'X-MB': '1'})
    assert r.status_code == 401
    assert client.get('/api/v1/account', headers={'Authorization': 'Basic ' + key}).status_code == 401
    assert client.get('/api/v1/account', headers={'Authorization': 'bearer ' + key, 'X-MB': ''}).status_code == 200


def test_bad_input_is_400_not_500(client, db):
    key = setup_trader(client, db, 20000)
    h = bearer(key)
    for body in ({'sku': SKU, 'ai': [{'provider': 'claude', 'tier': 'abc'}]}, {'sku': SKU, 'ai': [{'provider': 'claude', 'tier': True}]},
                 {'sku': SKU, 'ai': [{'provider': 'x', 'tier': 1}]}, {'sku': SKU, 'ai': [{'provider': [], 'tier': 1}]},
                 {'sku': SKU, 'ai': [{'provider': 'claude', 'tier': 1}, {'provider': 'claude', 'tier': 2}]},
                 {'sku': SKU, 'ai': [{'provider': 'claude', 'tier': 99}]}):
        r = client.post('/api/v1/quote', json=body, headers=h)
        assert r.status_code == 400 and r.json()['error'] == 'bad_ai', (body, r.text)
    assert client.post('/api/v1/quote', json={'sku': SKU, 'ai': ['claude']}, headers=h).json()['error'] == 'bad_request'
    assert client.post('/api/v1/quote', json={'sku': 'nope'}, headers=h).json()['error'] == 'bad_sku'
    assert client.post('/api/v1/quote', json={'sku': SKU, 'months': 2}, headers=h).json()['error'] == 'bad_term'
    assert client.post('/api/v1/quote', json={'model': 'Mac mini', 'chip': 'M4', 'cpu_cores': -1}, headers=h).json()['error'] == 'bad_variant'
    r = client.post('/api/v1/orders', content='{not json', headers=dict(h, **{'Content-Type': 'application/json'}))
    assert r.status_code == 400 and r.json()['error'] == 'bad_request' and r.json()['message']
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers=dict(h, **{'Idempotency-Key': 'x' * 65}))
    assert r.json()['error'] == 'bad_idempotency_key'
    assert client.post('/api/quote', json=dict(M4, ai={'gpt': {'tier': 'x'}})).json()['error'] == 'bad_ai'      # the website too
    assert client.get('/api/v1/orders?limit=100000', headers=h).status_code == 200
    assert client.get('/api/v1/orders?limit=abc', headers=h).json()['error'] == 'bad_request'
    assert client.get('/api/v1/orders?starting_after=MB0', headers=h).json()['error'] == 'bad_request'


def test_other_customers_data_is_invisible(client, db):
    key = setup_trader(client, db, 20000)
    add_machine(db)
    no = client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(key)).json()['order']['no']
    dev = client.get('/api/v1/devices', headers=bearer(key)).json()['data'][0]['id']
    client.post('/api/auth/logout')
    signup(client, db, email='other@example.com')
    approve(db, 'other@example.com')
    other = make_key(client)
    assert client.get('/api/v1/orders/' + no, headers=bearer(other)).status_code == 404
    assert client.get('/api/v1/devices/%d' % dev, headers=bearer(other)).status_code == 404
    assert client.post('/api/v1/devices/%d/renew' % dev, json={}, headers=idem(other)).status_code == 404
    assert client.get('/api/v1/orders', headers=bearer(other)).json()['data'] == []
    assert client.get('/api/v1/orders?starting_after=' + no, headers=bearer(other)).status_code == 400


def test_read_keys_never_see_passwords(client, db):
    signup(client, db)
    approve(db)
    trade, read = make_key(client), make_key(client, 'read')
    topup(client, 20000)
    add_machine(db)
    no = client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(trade)).json()['order']['no']
    for path in ('/api/v1/devices', '/api/v1/orders/' + no):
        text = client.get(path, headers=bearer(read)).text
        assert 'ssh-secret' not in text and 'uu-pass' not in text and 'sun-pass' not in text
    assert 'ssh-secret' in client.get('/api/v1/devices', headers=bearer(trade)).text


def _parallel(n, fn):
    out, threads = [None] * n, []
    for i in range(n):
        threads.append(threading.Thread(target=lambda i=i: out.__setitem__(i, fn(i))))
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    return out


def test_parallel_orders_cannot_overspend(client, db):
    key = setup_trader(client, db, 10000)            # enough for one machine only
    for i in range(4):
        add_machine(db, 'P%d' % i)

    def order(i):
        with TestClient(app) as c:
            return c.post('/api/v1/orders', json={'sku': SKU}, headers=idem(key)).status_code
    codes = _parallel(4, order)
    assert sorted(codes) == [201, 402, 402, 402], codes
    db.expire_all()
    u = db.execute(select(User).where(User.role == 'user')).scalar_one()
    assert u.balance == 10000 - PRICE and len(db.execute(select(Order)).scalars().all()) == 1


def test_parallel_retries_with_one_idempotency_key_order_once(client, db):
    key = setup_trader(client, db, 50000)
    for i in range(4):
        add_machine(db, 'P%d' % i)

    def order(i):
        with TestClient(app) as c:
            r = c.post('/api/v1/orders', json={'sku': SKU}, headers=dict(bearer(key), **{'Idempotency-Key': 'job-7'}))
            return r.status_code, r.json()['order']['no']
    res = _parallel(4, order)
    assert len({no for _, no in res}) == 1 and sorted(c for c, _ in res) == [200, 200, 200, 201]
    db.expire_all()
    assert len(db.execute(select(Order)).scalars().all()) == 1
    assert db.execute(select(User).where(User.role == 'user')).scalar_one().balance == 50000 - PRICE


def test_discount_code_guessing_is_limited(client, db):
    key = setup_trader(client, db)
    codes = [client.post('/api/v1/quote', json={'sku': SKU, 'discount_code': 'GUESS%d' % i}, headers=bearer(key)).status_code for i in range(31)]
    assert codes[:30] == [400] * 30 and codes[30] == 429


def test_key_hash_never_leaves_the_server(client, db):
    from app.models import ApiKey
    key = setup_trader(client, db)
    h = db.execute(select(ApiKey)).scalar_one().key_hash
    for path in ('/api/developer',):
        assert h not in client.get(path).text and key not in client.get(path).text
