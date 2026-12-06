"""Balance, top-ups, credit line, the overdue rule, API applications and keys, and the public API (v1)."""
from datetime import timedelta

from sqlalchemy import select

from app import billing, fulfill
from app.models import ApiKey, BalanceTxn, Device, Order, OutMail, TopUp, User, now
from test_flow import M4, add_machine, signup

SKU = 'mac-mini_m4_10c10g_16gb_256gb'
PRICE = 9990          # M4 16 GB / 256 GB, one month


def approve(db, email='buyer@example.com'):
    db.expire_all()
    u = db.execute(select(User).where(User.email == email)).scalar_one()
    u.api_access = 'approved'
    db.commit()
    return u


def make_key(client, scope='trade', ips=''):
    r = client.post('/api/developer/keys', json={'name': 'ci', 'scope': scope, 'allowed_ips': ips, 'password': 'goodpass123'})
    assert r.status_code == 200, r.text
    return r.json()['key']


def idem(key, value=None):
    """A trade request: the key plus a fresh Idempotency-Key (required for orders and renewals)."""
    import uuid
    return dict(bearer(key), **{'Idempotency-Key': value or str(uuid.uuid4())})


def bearer(key):
    return {'Authorization': 'Bearer ' + key, 'X-MB': ''}


def topup(client, cents):
    r = client.post('/api/wallet/topups', json={'amount': cents, 'pay_method': 'alipay'})
    assert r.status_code == 200, r.text
    r = client.post('/api/dev/topups/%s/pay' % r.json()['no'])
    assert r.status_code == 200 and r.json()['status'] == 'paid', r.text


def test_apply_then_keys_after_approval(client, db):
    signup(client, db)
    assert client.get('/api/developer').json()['access'] == 'none'
    r = client.post('/api/developer/apply', json={'use_case': 'short'})
    assert r.json()['error'] == 'use_case_short'
    r = client.post('/api/developer/apply', json={'company': 'Acme CI', 'use_case': 'Start build machines for our iOS CI from our scheduler.',
                                                  'volume': '6-20', 'lang': 'ja'})
    assert r.status_code == 200 and r.json()['access'] == 'pending'
    assert client.post('/api/developer/apply', json={'use_case': 'x' * 30}).json()['error'] == 'already_applied'
    assert client.post('/api/developer/keys', json={'name': 'ci'}).json()['error'] == 'api_not_approved'
    admin_mail = db.execute(select(OutMail).where(OutMail.kind == 'admin')).scalars().all()
    assert any('API' in m.subject for m in admin_mail)
    approve(db)
    key = make_key(client, 'read')
    assert key.startswith('mcy_live_') and len(key) == 49
    keys = client.get('/api/developer').json()['keys']
    assert len(keys) == 1 and keys[0]['hint'].startswith('mcy_live_') and key not in str(keys)
    stored = db.execute(select(ApiKey)).scalar_one()
    assert key not in (stored.key_hash, stored.prefix)                # only a hash is kept


def test_v1_authentication(client, db):
    signup(client, db)
    approve(db)
    read = make_key(client, 'read')
    # a signed-in browser without a key gets nothing: cookies are not used by /api/v1
    r = client.get('/api/v1/account')
    assert r.status_code == 401 and r.json()['error'] == 'missing_key' and 'Bearer' in r.json()['message']
    assert client.get('/api/v1/account', headers=bearer('mcy_live_' + 'x' * 40)).json()['error'] == 'invalid_key'
    r = client.get('/api/v1/account', headers=bearer(read))
    assert r.status_code == 200 and r.json()['balance'] == 0 and r.json()['currency'] == 'USD'
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(read))
    assert r.status_code == 403 and r.json()['error'] == 'insufficient_scope'
    # address allowlist
    only = make_key(client, 'read', '198.51.100.0/24')
    assert client.get('/api/v1/account', headers=bearer(only)).json()['error'] == 'ip_not_allowed'
    assert client.get('/api/v1/account', headers=dict(bearer(only), **{'X-Forwarded-For': '198.51.100.7'})).status_code == 200
    # suspended access, then revoked key
    u = approve(db)
    u.api_access = 'suspended'
    db.commit()
    assert client.get('/api/v1/account', headers=bearer(read)).json()['error'] == 'api_suspended'
    approve(db)
    kid = client.get('/api/developer').json()['keys'][-1]['id']
    client.post('/api/developer/keys/%d/revoke' % kid)
    assert client.get('/api/v1/account', headers=bearer(read)).json()['error'] == 'invalid_key'


def test_order_with_balance_idempotent(client, db):
    signup(client, db)
    approve(db)
    key = make_key(client)
    add_machine(db)
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(key))
    assert r.status_code == 402 and r.json()['error'] == 'insufficient_funds'
    assert db.execute(select(Order)).first() is None                  # nothing was created or charged
    topup(client, 15000)
    dry = client.post('/api/v1/orders', json={'sku': SKU, 'dry_run': True, 'max_total': PRICE - 1}, headers=bearer(key))
    assert dry.status_code == 409 and dry.json()['error'] == 'price_changed'
    h = dict(bearer(key), **{'Idempotency-Key': 'ci-run-42'})
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers=h)
    assert r.status_code == 201, r.text
    j = r.json()
    assert j['order']['status'] == 'delivered' and j['order']['amounts']['total'] == PRICE and j['order']['pay_method'] == 'balance'
    assert j['device']['connection']['ssh_password'] == 'ssh-secret' and j['account']['balance'] == 15000 - PRICE
    again = client.post('/api/v1/orders', json={'sku': SKU}, headers=h)
    assert again.status_code == 200 and again.json()['order']['no'] == j['order']['no']
    assert client.post('/api/v1/orders', json={'sku': SKU, 'months': 3}, headers=h).json()['error'] == 'idempotency_conflict'
    db.expire_all()
    assert db.execute(select(Order)).scalars().all().__len__() == 1
    kinds = [t.kind for t in db.execute(select(BalanceTxn).order_by(BalanceTxn.id)).scalars()]
    assert kinds == ['topup', 'charge']
    mail = db.execute(select(OutMail).where(OutMail.kind == 'delivered')).scalar_one()
    assert 'Guthaben' in mail.body                                    # German account: "Vom Guthaben abgebucht"
    # list endpoints
    assert client.get('/api/v1/orders', headers=bearer(key)).json()['data'][0]['no'] == j['order']['no']
    devs = client.get('/api/v1/devices', headers=bearer(key)).json()['data']
    assert devs[0]['status'] == 'active'
    tx = client.get('/api/v1/transactions?limit=1', headers=bearer(key)).json()
    assert tx['data'][0]['type'] == 'charge' and tx['has_more'] is True
    cat = client.get('/api/v1/catalog?in_stock=true', headers=bearer(key)).json()
    assert cat['machines'] == []                                      # the only machine is rented now
    q = client.post('/api/v1/quote', json={'sku': SKU, 'months': 12}, headers=bearer(key)).json()
    assert q['amounts']['total'] == round(PRICE * 12 * 0.85)


def test_out_of_stock_and_preorder(client, db):
    signup(client, db)
    approve(db)
    key = make_key(client)
    topup(client, 30000)
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(key))
    assert r.status_code == 409 and r.json()['error'] == 'out_of_stock'
    assert client.get('/api/v1/account', headers=bearer(key)).json()['balance'] == 30000
    r = client.post('/api/v1/orders', json={'sku': SKU, 'allow_preorder': True}, headers=idem(key))
    assert r.status_code == 201 and r.json()['order']['status'] == 'preorder' and r.json()['order']['preorder_deadline']
    assert r.json()['device']['connection'] is None


def test_rental_expiry_is_visible_before_the_maintenance_worker_runs(client, db):
    signup(client, db)
    approve(db)
    topup(client, 15000)
    key = make_key(client)
    add_machine(db)
    order = client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(key)).json()
    d = db.get(Device, order['device']['id'])
    assert d.status == 'active'
    d.ends_at = now() - timedelta(minutes=1)
    db.commit()
    h = bearer(key)
    detail = client.get('/api/v1/devices/%d' % d.id, headers=h).json()
    assert detail['status'] == 'expired' and detail['connection'] is None
    assert client.get('/api/v1/devices?status=active', headers=h).json()['data'] == []
    assert client.get('/api/v1/devices?status=expired', headers=h).json()['data'] == [detail]
    assert client.get('/api/v1/orders/' + order['order']['no'], headers=h).json()['device']['connection'] is None
    assert client.post('/api/v1/devices/%d/reboot' % d.id, headers=h).json()['error'] == 'inactive'


def test_credit_line_overdue_and_repay(client, db):
    signup(client, db)
    u = approve(db)
    u.credit_limit = 20000
    db.commit()
    key = make_key(client)
    add_machine(db, 'A')
    add_machine(db, 'B')
    r = client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(key))
    assert r.status_code == 201, r.text                                # started on credit
    acc = client.get('/api/v1/account', headers=bearer(key)).json()
    assert acc['balance'] == -PRICE and acc['available'] == 20000 - PRICE and acc['debt']['amount'] == PRICE and not acc['debt']['overdue']
    r = client.post('/api/v1/orders', json={'sku': SKU, 'months': 3}, headers=idem(key))
    assert r.json()['error'] == 'insufficient_funds'
    # the debt passes its due date: new orders and renewals stop, on the website too
    db.expire_all()
    u = db.get(User, u.id)
    u.debt_since = now() - timedelta(days=8)
    db.commit()
    assert client.post('/api/v1/orders', json={'sku': SKU}, headers=idem(key)).json()['error'] == 'account_overdue'
    web = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay'))
    assert web.status_code == 402 and web.json()['error'] == 'account_overdue'
    dev = client.get('/api/v1/devices', headers=bearer(key)).json()['data'][0]
    assert client.post('/api/v1/devices/%d/renew' % dev['id'], json={}, headers=idem(key)).json()['error'] == 'account_overdue'
    assert dev['status'] == 'active'                                   # the running machine is not touched
    db.expire_all()
    n1, n2 = billing.warn_overdue(db), billing.warn_overdue(db)
    db.commit()
    assert (n1, n2) == (1, 0)
    assert db.execute(select(OutMail).where(OutMail.kind == 'overdue')).scalar_one().to == 'buyer@example.com'
    topup(client, 10000)                                                # repaying clears the debt and the block
    acc = client.get('/api/v1/account', headers=bearer(key)).json()
    assert acc['balance'] == 10000 - PRICE and acc['debt']['amount'] == 0 and acc['debt']['since'] is None
    r = client.post('/api/v1/devices/%d/renew' % dev['id'], json={'months': 1}, headers=idem(key))
    assert r.status_code == 201 and r.json()['order']['type'] == 'renew'
    db.expire_all()
    d = db.get(Device, dev['id'])
    assert d.ends_at > now() + timedelta(days=55)


def test_web_order_paid_from_balance_and_refund(client, db):
    signup(client, db)
    add_machine(db)
    topup(client, 10000)
    r = client.post('/api/orders', json=dict(M4, months=1, pay_method='balance'))
    assert r.status_code == 200 and r.json()['status'] == 'delivered' and r.json()['pay_url'] is None
    w = client.get('/api/wallet').json()
    assert w['balance'] == 10000 - PRICE and [t['kind'] for t in w['txns']] == ['charge', 'topup']
    o = db.execute(select(Order)).scalar_one()
    s = db
    billing.refund_order(s, o)
    s.commit()
    assert client.get('/api/wallet').json()['balance'] == 10000


def test_topup_rules_and_gateway_callback(client, db, epay_gateway):
    epay_gateway['trade_no'] = 'G1'
    from app import epay, store
    signup(client, db)
    assert client.post('/api/wallet/topups', json={'amount': 500}).json()['error'] == 'bad_amount'
    assert client.post('/api/wallet/topups', json={'amount': 1050}).json()['error'] == 'bad_amount'
    for k, v in (('epay_gateway', 'https://pay.example.com/'), ('epay_pid', '1001'), ('epay_key', 'k3y')):
        store.put(db, k, v)
    db.commit()
    r = client.post('/api/wallet/topups', json={'amount': 5000, 'pay_method': 'alipay', 'lang': 'fr'})
    t = r.json()
    assert 'pay.example.com' in t['pay_url'] and t['amount_cny'] == 36000
    params = {'pid': '1001', 'trade_no': 'G1', 'out_trade_no': t['no'], 'type': 'alipay', 'name': 'x', 'money': '360.00', 'trade_status': 'TRADE_SUCCESS'}
    params['sign'] = epay.sign(params, 'k3y')
    params['sign_type'] = 'MD5'
    assert client.post('/api/pay/notify', data=params).text == 'success'
    assert client.post('/api/pay/notify', data=params).text == 'success'      # repeated callback: credited once
    assert client.get('/api/wallet').json()['balance'] == 5000
    r = client.get('/api/pay/return', params=dict(params, l='fr'), follow_redirects=False)
    assert r.headers['location'] == '/fr/account/?tab=balance&topup=' + t['no']


def test_stale_topups_cancelled(client, db):
    signup(client, db)
    no = client.post('/api/wallet/topups', json={'amount': 2000}).json()['no']
    t = db.execute(select(TopUp)).scalar_one()
    t.created_at = now() - timedelta(hours=2)
    db.commit()
    assert billing.cancel_stale_topups(db, 30) == 1
    db.commit()
    assert client.get('/api/wallet/topups/' + no).json()['status'] == 'cancelled'
