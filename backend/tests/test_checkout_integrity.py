from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select

from app import billing, store
from app.db import SessionLocal
from app.models import BalanceTxn, BrowserCheckout, DiscountCode, Order, TopUp, User
from test_flow import M4, signup


def test_shared_checkout_key_debits_balance_once(client, db):
    signup(client, db)
    user = db.execute(select(User)).scalar_one()
    billing.post(db, billing.lock(db, user.id), 'adjust', 30000)
    db.commit()
    headers = {'Idempotency-Key': 'website-purchase-1'}
    payload = dict(M4, pay_method='balance', max_total=9990)

    def submit():
        return client.post('/api/orders', json=payload, headers=headers)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = list(pool.map(lambda _: submit(), range(2)))
    assert first.status_code == second.status_code == 200
    assert first.json()['no'] == second.json()['no']
    assert client.post('/api/orders', json=dict(payload, months=3), headers=headers).json()['error'] == 'idempotency_conflict'
    with SessionLocal() as check:
        assert check.execute(select(Order)).scalar_one().no == first.json()['no']
        assert check.execute(select(BalanceTxn).filter_by(kind='charge')).scalar_one().amount == -9990
        assert check.execute(select(BrowserCheckout)).scalar_one().local_no == first.json()['no']


def test_rate_change_requires_a_new_checkout_confirmation(client, db):
    signup(client, db)
    payload = {'amount': 5000, 'pay_method': 'alipay'}
    quote = client.post('/api/wallet/topups/quote', json=payload).json()
    store.put(db, 'rate', '8.00')
    db.commit()
    headers = {'Idempotency-Key': 'website-topup-1'}
    stale = client.post('/api/wallet/topups', json=dict(payload, max_total=quote['total'], expected_total_cny=quote['total_cny']),
                        headers=headers)
    assert stale.status_code == 409 and stale.json()['error'] == 'price_changed'
    assert db.execute(select(TopUp)).first() is None
    fresh = client.post('/api/wallet/topups/quote', json=payload).json()
    body = dict(payload, max_total=fresh['total'], expected_total_cny=fresh['total_cny'])
    created = client.post('/api/wallet/topups', json=body, headers=headers)
    replay = client.post('/api/wallet/topups', json=body, headers=headers)
    assert created.status_code == replay.status_code == 200
    assert created.json()['no'] == replay.json()['no']
    assert created.json()['amount_cny'] == 40000


def test_two_accounts_cannot_reserve_the_last_discount(client, db):
    from fastapi.testclient import TestClient

    signup(client, db)
    db.add(DiscountCode(code='LAST', kind='fixed', value=100, max_uses=1))
    db.commit()
    with TestClient(client.app, headers={'X-MB': '1'}) as other:
        signup(other, db, email='other-buyer@example.com')
        payload = dict(M4, pay_method='alipay', code='LAST', max_total=9890, expected_total_cny=71208)
        def submit(site):
            return site.post('/api/orders', json=payload, headers={'Idempotency-Key': 'discount-reservation'})

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(submit, (client, other)))
    assert sorted(response.status_code for response in results) == [200, 400]
    rejected = next(response for response in results if response.status_code == 400)
    assert rejected.json()['error'] == 'discount_used_up'
    assert db.execute(select(Order).where(Order.discount_code == 'LAST')).scalar_one().status == 'unpaid'
