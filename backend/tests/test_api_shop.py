"""The shop in the public API (v1): Claude activation and ready-made accounts bought with an API key, paid from the
balance, idempotent, with max_total, dry_run, pre-orders, reveal and the shop_order.delivered webhook."""
import concurrent.futures as cf
import json

from sqlalchemy import select

from app import webhooks
from app.config import settings
from app.models import AuditLog, CardCode, CardOrder, CardSku, WebhookDelivery
from test_api_v1 import SKU, approve, bearer, idem, make_key, topup
from test_cards import product, stock
from test_flow import add_machine, signup
from test_ops import hook_server  # noqa: F401  (fixture)


def shop_customer(client, db, cents=10000, scope='trade'):
    signup(client, db)
    approve(db)
    topup(client, cents)
    return make_key(client, scope)


def claude(db, **sku):
    p, s = product(db, slug='claude-pro', **dict(dict(label='1 个月', label_en='1 month', price=2200, max_qty=5), **sku))
    p.brand, p.name, p.name_en, p.category = 'Claude', 'Claude Pro', 'Claude Pro', 'membership'
    db.commit()
    return p, s


def test_products_list_options_prices_and_stock(client, db):
    key = shop_customer(client, db)
    p, s = claude(db)
    stock(db, s, 'CODE-0001', 'CODE-0002')
    j = client.get('/api/v1/shop/products', headers=bearer(key)).json()
    assert j['currency'] == 'USD'
    item = j['products'][0]
    assert item['slug'] == 'claude-pro' and item['category'] == 'activation' and item['name'] == 'Claude Pro'
    assert item['skus'] == [{'id': s.id, 'label': '1 month', 'price': 2200, 'max_qty': 5, 'state': 'in', 'in_stock': 2, 'preorder_hours': 72}]


def test_buy_reveal_and_replay(client, db):
    key = shop_customer(client, db)
    p, s = claude(db)
    stock(db, s, 'CODE-0001', 'CODE-0002')
    dry = client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'qty': 2, 'dry_run': True}, headers=bearer(key)).json()
    assert dry['dry_run'] is True and dry['total'] == 4400 and dry['would_be'] == 'delivered' and dry['balance_after'] == 5600
    h = idem(key, 'shop-1')
    r = client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'qty': 2, 'reference': 'cust-7', 'max_total': 4400}, headers=h)
    assert r.status_code == 201, r.text
    o = r.json()['shop_order']
    assert o['status'] == 'delivered' and o['total'] == 4400 and o['reference'] == 'cust-7' and o['revealed'] is False
    assert r.json()['account']['balance'] == 5600
    again = client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'qty': 2, 'reference': 'cust-7', 'max_total': 4400}, headers=h)
    assert again.status_code == 200 and again.json()['shop_order']['no'] == o['no']
    assert again.json()['account']['balance'] == 5600                                   # charged once
    other = client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'qty': 1, 'max_total': 4400}, headers=h)
    assert other.status_code == 409 and other.json()['error'] == 'idempotency_conflict'
    read = make_key(client, 'read')
    assert client.post('/api/v1/shop/orders/%s/reveal' % o['no'], headers=bearer(read)).json()['error'] == 'insufficient_scope'
    items = client.post('/api/v1/shop/orders/%s/reveal' % o['no'], headers=bearer(key)).json()
    assert sorted(items['items']) == ['CODE-0001', 'CODE-0002']
    db.expire_all()
    assert db.execute(select(CardOrder)).scalar_one().revealed_at is not None
    assert db.execute(select(AuditLog).where(AuditLog.action == 'card_reveal')).first()
    listed = client.get('/api/v1/shop/orders?reference=cust-7', headers=bearer(read)).json()
    assert [x['no'] for x in listed['data']] == [o['no']] and listed['data'][0]['revealed'] is True
    assert client.get('/api/v1/shop/orders/' + o['no'], headers=bearer(read)).json()['shop_order']['no'] == o['no']


def test_rules_for_buying_through_the_api(client, db, monkeypatch):
    key = shop_customer(client, db, cents=3000)
    p, s = claude(db)
    stock(db, s, 'CODE-0001')
    buy = lambda body, **kw: client.post('/api/v1/shop/orders', json=body, headers=idem(key))
    assert buy({'sku_id': 999999, 'max_total': 1}).json()['error'] == 'not_for_sale'
    assert buy({'sku_id': s.id, 'qty': 0, 'max_total': 1}).json()['error'] == 'bad_quantity'
    assert buy({'sku_id': s.id, 'qty': 6, 'max_total': 99999}).json()['error'] == 'bad_quantity'
    assert buy({'sku_id': s.id, 'qty': 1, 'max_total': 2100}).json()['error'] == 'price_changed'
    assert buy({'sku_id': s.id, 'qty': 2, 'max_total': 4400}).json()['error'] == 'out_of_stock'
    assert buy({'sku_id': s.id, 'qty': 1, 'quantity': 1}).json()['error'] == 'bad_request'
    monkeypatch.setattr(settings, 'dev_mode', False)
    assert buy({'sku_id': s.id, 'qty': 1}).json()['error'] == 'missing_max_total'
    monkeypatch.setattr(settings, 'dev_mode', True)
    assert client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'max_total': 2200}).json()['error'] == 'missing_key'
    assert client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'max_total': 2200}, headers=bearer(key)).json()['error'] == 'missing_idempotency_key'
    assert buy({'sku_id': s.id, 'qty': 1, 'max_total': 2200}).status_code == 201
    stock(db, s, 'CODE-0002')
    r = buy({'sku_id': s.id, 'qty': 1, 'max_total': 2200})                            # 800 cents left
    assert r.status_code == 402 and r.json()['error'] == 'insufficient_funds'


def test_preorder_needs_allow_preorder_and_is_delivered_with_a_webhook(client, db, hook_server):
    key = shop_customer(client, db)
    p, s = claude(db, preorder=True, ship_hours=48)
    r = client.post('/api/v1/webhooks', json={'url': 'https://hooks.example.com/shop', 'events': ['shop_order.delivered']}, headers=bearer(key))
    assert r.status_code == 201, r.text
    body = {'sku_id': s.id, 'qty': 1, 'max_total': 2200}
    assert client.post('/api/v1/shop/orders', json=body, headers=idem(key)).json()['error'] == 'out_of_stock'
    r = client.post('/api/v1/shop/orders', json=dict(body, allow_preorder=True), headers=idem(key))
    assert r.status_code == 201 and r.json()['shop_order']['status'] == 'preorder' and r.json()['shop_order']['preorder_deadline']
    no = r.json()['shop_order']['no']
    assert client.post('/api/v1/shop/orders/%s/reveal' % no, headers=bearer(key)).json()['error'] == 'not_delivered'
    stock(db, s, 'LATE-0001')                                                        # importing codes fills the pre-order
    db.expire_all()
    assert db.execute(select(CardOrder)).scalar_one().status == 'delivered'
    d = db.execute(select(WebhookDelivery)).scalar_one()
    import json
    assert d.event == 'shop_order.delivered' and json.loads(d.payload)['data']['shop_order']['no'] == no
    assert 'LATE-0001' not in d.payload                                               # never the codes in a webhook
    assert 'shop_order.delivered' in webhooks.EVENTS


def test_parallel_purchases_never_overdraw_the_balance(client, db):
    key = shop_customer(client, db, cents=4400)                                     # enough for exactly two
    p, s = claude(db)
    stock(db, s, *['CODE-%04d' % i for i in range(6)])

    def go(i):
        r = client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'qty': 1, 'max_total': 2200}, headers=idem(key))
        return r.status_code

    with cf.ThreadPoolExecutor(6) as ex:
        codes = list(ex.map(go, range(6)))
    assert codes.count(201) == 2 and codes.count(402) == 4, codes
    assert client.get('/api/v1/account', headers=bearer(key)).json()['balance'] == 0


def test_preview_matches_shop_purchase_restrictions(client, db):
    key = shop_customer(client, db)
    p, s = claude(db)
    stock(db, s, 'CODE-0001')
    body = {'sku_id': s.id, 'max_total': s.price - 1, 'dry_run': True}

    def preview():
        db.commit()
        r = client.post('/api/v1/shop/orders', json=body, headers=bearer(key))
        return r.status_code, r.json()['error']

    assert preview() == (409, 'price_changed')
    body['max_total'] = s.price
    p.daily_limit = s.price - 1
    assert preview() == (429, 'over_limit')
    p.daily_limit, p.pay_methods = 0, 'alipay'
    assert preview() == (400, 'bad_pay_method')
    assert db.scalar(select(CardOrder.id)) is None


def test_replay_survives_delisting_and_prevents_cross_purchase_charges(client, db, hook_server, monkeypatch):
    key = shop_customer(client, db, cents=30000)
    p, s = claude(db)
    stock(db, s, 'CODE-0001')
    add_machine(db)
    hook = client.post('/api/v1/webhooks', headers=bearer(key), json={'url': 'https://hooks.example.com/paid',
                       'events': ['shop_order.delivered', 'order.paid']})
    assert hook.status_code == 201
    shop_body = {'sku_id': s.id, 'reference': 'customer-A', 'max_total': s.price}
    machine_body = {'sku': SKU, 'reference': 'customer-B', 'max_total': 9990}
    a, b = idem(key, 'intent-A'), idem(key, 'intent-B')
    placed = client.post('/api/v1/shop/orders', headers=a, json=shop_body)
    assert placed.status_code == 201
    p.active = False
    db.commit()
    retry = client.post('/api/v1/shop/orders', headers=a, json=shop_body)
    assert retry.status_code == 200 and retry.json()['shop_order']['no'] == placed.json()['shop_order']['no']
    assert retry.json()['account']['balance'] == placed.json()['account']['balance']
    assert client.post('/api/v1/orders', headers=a, json=machine_body).json()['error'] == 'idempotency_conflict'
    machine = client.post('/api/v1/orders', headers=b, json=machine_body)
    assert machine.status_code == 201
    monkeypatch.setattr('app.pricing.all_specs', lambda: [])
    retry = client.post('/api/v1/orders', headers=b, json=machine_body)
    assert retry.status_code == 200 and retry.json()['order']['no'] == machine.json()['order']['no']
    assert client.post('/api/v1/shop/orders', headers=b, json=shop_body).json()['error'] == 'idempotency_conflict'
    events = {x.event: json.loads(x.payload)['data'] for x in db.scalars(select(WebhookDelivery))}
    assert events['shop_order.delivered']['shop_order']['reference'] == 'customer-A'
    assert events['order.paid']['order']['reference'] == 'customer-B'
    assert client.get('/api/v1/account', headers=bearer(key)).json()['balance'] == 30000 - s.price - 9990


def test_instant_order_requires_reservable_stock(client, db):
    key = shop_customer(client, db)
    _, s = claude(db, preorder=True)
    stock(db, s, 'CODE-0001')
    # A concurrent checkout has reserved the last code but has not committed yet.
    db.execute(select(CardCode).with_for_update()).scalar_one()
    body = {'sku_id': s.id, 'max_total': s.price}
    h = idem(key)
    r = client.post('/api/v1/shop/orders', headers=h, json=body)
    assert r.status_code == 409 and r.json()['error'] == 'out_of_stock'
    db.rollback()
    assert db.scalar(select(CardOrder.id)) is None
    assert client.get('/api/v1/account', headers=bearer(key)).json()['balance'] == 10000
    assert client.post('/api/v1/shop/orders', headers=h, json=body).status_code == 201


def test_shop_orders_are_private(client, db):
    key = shop_customer(client, db)
    p, s = claude(db)
    stock(db, s, 'CODE-0001')
    no = client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'max_total': 2200}, headers=idem(key)).json()['shop_order']['no']
    client.post('/api/auth/logout')
    signup(client, db, email='other@example.com')
    approve(db, 'other@example.com')
    key2 = make_key(client)
    assert client.get('/api/v1/shop/orders/' + no, headers=bearer(key2)).status_code == 404
    assert client.post('/api/v1/shop/orders/%s/reveal' % no, headers=bearer(key2)).status_code == 404
    assert client.get('/api/v1/shop/orders', headers=bearer(key2)).json()['data'] == []


def test_shop_responses_match_the_documented_shapes(client, db):
    from app.api import v1_schema as S
    key = shop_customer(client, db)
    p, s = claude(db)
    stock(db, s, 'CODE-0001')
    S.ShopCatalog.model_validate(client.get('/api/v1/shop/products', headers=bearer(key)).json())
    S.ShopDryRun.model_validate(client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'dry_run': True}, headers=bearer(key)).json())
    placed = client.post('/api/v1/shop/orders', json={'sku_id': s.id, 'max_total': 2200}, headers=idem(key)).json()
    S.ShopOrderResult.model_validate(placed)
    no = placed['shop_order']['no']
    S.ShopOrderDetail.model_validate(client.get('/api/v1/shop/orders/' + no, headers=bearer(key)).json())
    S.ShopOrderList.model_validate(client.get('/api/v1/shop/orders', headers=bearer(key)).json())
    S.ShopItems.model_validate(client.post('/api/v1/shop/orders/%s/reveal' % no, headers=bearer(key)).json())
    spec = client.get('/api/v1/openapi.json').json()
    assert '/api/v1/shop/orders' in spec['paths'] and spec['paths']['/api/v1/shop/orders/{no}/reveal']['post']['x-macyun-scope'] == 'secret'
