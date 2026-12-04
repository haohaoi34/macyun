"""USDT payments through epusdt: creating the checkout, and trusting a callback only when signature, merchant, amount
and the gateway's own status all agree."""
import json

import pytest
from sqlalchemy import select

from app import epusdt, store
from app.models import Order, PaymentAttempt, PaymentReceipt, TopUp
from test_flow import M4, add_machine, signup

KEY = 'epusdt_secret_key'
BASE = 'https://pay.example.com'


def test_signature_matches_epusdt_documentation():
    # the worked example from https://epusdt.com/api/payment (GMPay HMAC-SHA256)
    p = {'pid': '1000', 'order_id': 'ORD202605230001', 'currency': 'cny', 'token': 'usdt', 'network': 'tron', 'amount': '100',
         'notify_url': 'https://merchant.example/notify', 'redirect_url': 'https://merchant.example/return', 'name': 'VIP'}
    assert epusdt.sign(p, KEY) == '6f874b1919d95081835e2809b620e354a5866f5a6dbb2e432d1627f1eb10059d'


@pytest.fixture
def gateway(monkeypatch, db):
    for k, v in (('epusdt_base', BASE), ('epusdt_pid', '1000'), ('epusdt_key', KEY)):
        store.put(db, k, v)
    db.commit()
    calls = {'create': [], 'status': {}}

    def fake(method, url, data=None):
        if method == 'POST':
            assert epusdt.sign(data, KEY) == data['signature'] and data['currency'] == 'usd'
            calls['create'].append(data)
            tid = 'T%d' % len(calls['create'])
            return {'status_code': 200, 'message': 'success',
                    'data': {'trade_id': tid, 'order_id': data['order_id'], 'payment_url': BASE + '/pay/checkout-counter/' + tid,
                             'expiration_time': 4102444800, 'actual_amount': 99.9, 'token': 'USDT'}}
        tid = url.rsplit('/', 1)[1]
        return {'status_code': 200, 'data': {'trade_id': tid, 'status': calls['status'].get(tid, 1)}}
    monkeypatch.setattr(epusdt, '_call', fake)
    return calls


def callback(order_id, amount, trade='T1', status=2, key=KEY, pid='1000'):
    body = {'pid': pid, 'trade_id': trade, 'order_id': order_id, 'amount': amount, 'actual_amount': 99.9,
            'receive_address': 'TTestTronAddress001', 'token': 'USDT', 'block_transaction_id': '0xabc', 'status': status}
    raw = json.dumps(body)
    canon = {k: (v if isinstance(v, str) else json.dumps(v)) for k, v in body.items()}
    body['signature'] = epusdt.sign(canon, key)
    return json.dumps(body).replace(raw[1:-1], raw[1:-1])


def test_order_paid_with_usdt(client, db, gateway):
    signup(client, db)
    add_machine(db)
    r = client.post('/api/orders', json=dict(M4, months=1, pay_method='usdt'))
    assert r.status_code == 200, r.text
    no, url = r.json()['no'], r.json()['pay_url']
    assert url == BASE + '/pay/checkout-counter/T1'
    sent = gateway['create'][0]
    assert sent['amount'] == '99.90' and sent['order_id'] == no and sent['notify_url'].endswith('/api/pay/usdt/notify')
    assert 'token' not in sent                                       # the customer picks the network on the checkout page
    o = db.execute(select(Order)).scalar_one()
    assert o.total_cny == 0 and o.pay_ref == 'T1'
    # paying again reuses the open checkout
    assert client.post('/api/orders/%s/pay' % no).json()['pay_url'] == url and len(gateway['create']) == 1
    # a forged callback (wrong key), a wrong amount, and a trade the gateway has not confirmed are all refused
    h = {'Content-Type': 'application/json'}
    assert client.post('/api/pay/usdt/notify', content=callback(no, 99.9, key='guess'), headers=h).text == 'fail'
    assert client.post('/api/pay/usdt/notify', content=callback(no, 99.9, pid='999'), headers=h).text == 'fail'
    assert client.post('/api/pay/usdt/notify', content=callback(no, 99.9), headers=h).text == 'fail'      # status check says unpaid
    db.expire_all()
    assert db.get(Order, o.id).status == 'unpaid'
    gateway['status']['T1'] = 2
    assert client.post('/api/pay/usdt/notify', content=callback(no, 99.9), headers=h).text == 'ok'
    assert client.post('/api/pay/usdt/notify', content=callback(no, 99.9), headers=h).text == 'ok'        # repeated: no effect
    db.expire_all()
    o = db.get(Order, o.id)
    assert o.status == 'delivered' and o.trade_no == 'T1'
    r = client.get('/api/pay/usdt/return?no=%s&l=ja' % no, follow_redirects=False)
    assert r.status_code == 303 and r.headers['location'] == '/ja/orders/?no=' + no


def test_topup_with_usdt_and_expired_checkout(client, db, gateway):
    signup(client, db)
    t = client.post('/api/wallet/topups', json={'amount': 5000, 'pay_method': 'usdt'}).json()
    assert t['pay_url'].endswith('/T1') and t['amount_cny'] == 0
    row = db.execute(select(TopUp)).scalar_one()
    from app.models import now
    row.pay_expires = now()                                            # the gateway checkout expired
    db.commit()
    again = client.post('/api/wallet/topups/%s/pay' % t['no']).json()
    assert again['pay_url'].endswith('/T2') and gateway['create'][1]['order_id'] == t['no'] + '-2'
    gateway['status']['T2'] = 2
    h = {'Content-Type': 'application/json'}
    assert client.post('/api/pay/usdt/notify', content=callback(t['no'] + '-2', 50, trade='T2'), headers=h).text == 'ok'
    assert client.get('/api/wallet').json()['balance'] == 5000
    assert client.post('/api/pay/usdt/notify', content=callback(t['no'] + '-2', 50, trade='T2'), headers=h).text == 'ok'
    assert client.get('/api/wallet').json()['balance'] == 5000          # credited once
    gateway['status']['T1'] = 2
    assert client.post('/api/pay/usdt/notify', content=callback(t['no'], 50, trade='T1'), headers=h).text == 'ok'
    assert client.get('/api/wallet').json()['balance'] == 5000
    receipt = db.execute(select(PaymentReceipt).where(PaymentReceipt.trade_no == 'T1')).scalar_one()
    assert (receipt.state, receipt.reason) == ('review', 'additional_receipt')


def test_gateway_down_is_a_clean_error(client, db, monkeypatch):
    for k, v in (('epusdt_base', BASE), ('epusdt_pid', '1000'), ('epusdt_key', KEY)):
        store.put(db, k, v)
    db.commit()

    calls = []

    def down(*a, **k):
        calls.append(a)
        raise epusdt.GatewayError('unreachable')
    monkeypatch.setattr(epusdt, '_call', down)
    signup(client, db)
    payload = dict(M4, months=1, pay_method='usdt', max_total=9990)
    headers = {'Idempotency-Key': 'checkout-retry'}
    r = client.post('/api/orders', json=payload, headers=headers)
    assert r.status_code == 503 and r.json()['error'] == 'pay_unavailable'
    assert db.execute(select(Order)).scalar_one().status == 'unpaid'
    assert db.execute(select(PaymentAttempt)).scalar_one().state == 'unknown'
    assert client.post('/api/orders', json=payload, headers=headers).status_code == 503
    assert len(calls) == 1


def test_late_create_response_can_be_reconciled_by_provider_identity(client, db, monkeypatch, gateway):
    from app import payments
    from app.models import now

    signup(client, db)

    def lost_response(*args, **kwargs):
        raise epusdt.GatewayError('unreachable')

    monkeypatch.setattr(epusdt, 'create', lost_response)
    assert client.post('/api/orders', json=dict(M4, pay_method='usdt'), headers={'Idempotency-Key': 'lost-response'}).status_code == 503
    order = db.execute(select(Order)).scalar_one()
    trade = 'RECOVERED'
    monkeypatch.setattr(epusdt, 'trade_status', lambda base, tid: {'trade_id': tid, 'status': 2})
    headers = {'Content-Type': 'application/json'}
    assert client.post('/api/pay/usdt/notify', content=callback(order.no, 99.9, trade=trade), headers=headers).text == 'fail'
    receipt = db.execute(select(PaymentReceipt)).scalar_one()
    assert receipt.state == 'pending'
    receipt.next_at = now()
    db.commit()
    monkeypatch.setattr(epusdt, 'trade_status', lambda base, tid: {'trade_id': tid, 'status': 2, 'order_id': order.no, 'amount': '99.90'})
    payments.reconcile_pending(db)
    db.expire_all()
    assert receipt.state == 'applied'
    assert order.status == 'preorder'
    assert db.execute(select(PaymentAttempt)).scalar_one().trade_no == trade


def test_foreign_checkout_url_is_refused(client, db, monkeypatch):
    for k, v in (('epusdt_base', BASE), ('epusdt_pid', '1000'), ('epusdt_key', KEY)):
        store.put(db, k, v)
    db.commit()
    monkeypatch.setattr(epusdt, '_call', lambda *a, **k: {'status_code': 200, 'data': {'trade_id': 'X', 'payment_url': 'https://evil.example/x'}})
    signup(client, db)
    assert client.post('/api/orders', json=dict(M4, months=1, pay_method='usdt')).json()['error'] == 'pay_unavailable'


def test_wechat_pay_is_gone(client, db):
    signup(client, db)
    assert client.get('/api/config').json()['methods'] == ['alipay', 'usdt']
    assert client.post('/api/orders', json=dict(M4, months=1, pay_method='wxpay')).json()['error'] == 'bad_pay_method'
