"""Customer discounts (rent / AI), refunds in part or in full, giving a machine to a customer, assigning a pre-order to
any free machine, automatic renewal, late pre-orders, and the database safeguards (ledger constraint, audit log)."""
from datetime import timedelta

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app import fulfill, pricing, tasks
from app.models import AuditLog, BalanceTxn, Device, Machine, Order, OutMail, User, now
from test_api_v1 import topup
from test_flow import M4, add_machine, admin_login, csrf, signup

GPT1 = {'claude': {'tier': 2}}          # Claude Max


def buyer(db):
    return db.execute(select(User).where(User.email == 'buyer@example.com')).scalar_one()


def as_admin(client, db):
    client.cookies.clear()
    admin_login(client, db)


def post(client, url, **data):
    r = client.post(url, data=dict(data, csrf=csrf(client, url.split('#')[0])), follow_redirects=False)
    return r.headers.get('location', '')


# ---------- customer discount ----------

def test_customer_discount_applies_to_rent_and_ai_but_not_with_a_better_code(client, db):
    signup(client, db)
    u = buyer(db)
    as_admin(client, db)
    loc = post(client, '/admin/users/%d' % u.id, action='discount', rent_pct='10', ai_pct='20', until='', note='agent')
    assert 'ok=' in loc
    db.expire_all()
    assert (buyer(db).rent_discount_pct, buyer(db).ai_discount_pct) == (10, 20)
    assert db.execute(select(AuditLog).where(AuditLog.action == 'user_discount')).scalar_one()

    client.cookies.clear()
    client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'})
    assert client.get('/api/me').json()['discount'] == {'rent_pct': 10, 'ai_pct': 20, 'until': None}
    q = client.post('/api/quote', json=dict(M4, months=1, ai=GPT1)).json()
    full = pricing.quote(*[M4[k] for k in ('model', 'chip', 'cpu', 'gpu', 'memory_gb', 'storage_gb')], 1, GPT1)
    assert q['discount_source'] == 'user' and q['discount'] == pricing.percent_of(full['rent'], 10)
    assert q['ai_discount'] == pricing.percent_of(full['ai_monthly'], 20)
    assert q['total'] == full['total'] - q['discount'] - q['ai_discount']

    add_machine(db)
    o = client.post('/api/orders', json=dict(M4, months=1, ai=GPT1, pay_method='alipay')).json()
    order = db.execute(select(Order).where(Order.no == o['no'])).scalar_one()
    assert (order.discount_source, order.discount, order.ai_discount, order.total) == ('user', q['discount'], q['ai_discount'], q['total'])

    # an expired discount no longer counts
    u = buyer(db)
    u.discount_until = now() - timedelta(minutes=1)
    db.commit()
    q2 = client.post('/api/quote', json=dict(M4, months=1, ai=GPT1)).json()
    assert q2['discount'] == 0 and q2['ai_discount'] == 0 and 'discount' not in client.get('/api/me').json()


def test_a_bigger_discount_code_wins_and_is_the_only_one_used(client, db):
    from app.models import DiscountCode
    db.add(DiscountCode(code='HALF', kind='percent', value=50))
    db.commit()
    signup(client, db)
    u = buyer(db)
    u.rent_discount_pct = 10
    db.commit()
    q = client.post('/api/quote', json=dict(M4, months=1, code='HALF')).json()
    assert q['discount_source'] == 'code' and q['code'] == 'HALF'
    u.rent_discount_pct = 80
    db.commit()
    q = client.post('/api/quote', json=dict(M4, months=1, code='HALF')).json()
    assert q['discount_source'] == 'user' and q['code'] is None                   # the code is not used up


def test_discount_needs_valid_numbers(client, db):
    signup(client, db)
    u = buyer(db)
    as_admin(client, db)
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='discount', rent_pct='120', ai_pct='0')
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='discount', rent_pct='5', ai_pct='0', until='2020-01-01')


# ---------- refunds ----------

def test_gateway_order_can_be_refunded_to_the_balance_in_parts(client, db):
    signup(client, db)
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    as_admin(client, db)
    url = '/admin/orders/' + no
    assert 'err=' in post(client, url, action='refund', refund_amount='10', refund_to='original')      # needs the refund number
    assert 'ok=' in post(client, url, action='refund', refund_amount='10', refund_to='balance', remark='3 days down')
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert o.status == 'delivered' and o.refund_amount == 1000 and o.device.status == 'active'
    assert buyer(db).balance == 1000
    assert db.execute(select(OutMail).where(OutMail.kind == 'refund')).scalars().first()
    # the rest, back through Alipay, ends the rental
    assert 'ok=' in post(client, url, action='refund', refund_to='original', refund_ref='ALI-REFUND-1')
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert o.status == 'refunded' and o.refund_amount == o.total and o.device.status == 'released'
    assert o.device.machine.status == 'recycle' and o.device.machine.dirty
    assert buyer(db).balance == 1000                                               # the Alipay part did not touch the balance


# ---------- assigning machines ----------

def test_preorder_can_take_a_different_machine_only_when_confirmed(client, db):
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    big = add_machine(db, label='BIG', memory_gb=24)
    as_admin(client, db)
    url = '/admin/orders/' + no
    assert 'BIG' in client.get(url).text
    assert 'err=' in post(client, url, action='assign', machine_id=str(big.id))
    assert 'ok=' in post(client, url, action='assign', machine_id=str(big.id), other_spec='1')
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert o.status == 'delivered' and o.device.machine_id == big.id and o.memory_gb == 16      # billed as ordered


def test_admin_gives_a_machine_free_or_from_the_balance(client, db):
    signup(client, db)
    topup(client, 50000)
    m1 = add_machine(db, label='GIFT')
    m2 = add_machine(db, label='PAID')
    u = buyer(db)
    as_admin(client, db)
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='give_machine', machine_id=str(m1.id), months='1', charge='free')
    loc = post(client, '/admin/users/%d' % u.id, action='give_machine', machine_id=str(m1.id), months='1', charge='free',
               remark='trial for a reseller')
    assert '/admin/orders/MB' in loc
    loc = post(client, '/admin/users/%d' % u.id, action='give_machine', machine_id=str(m2.id), months='3', charge='balance')
    assert '/admin/orders/MB' in loc
    db.expire_all()
    free, paid = db.execute(select(Order).order_by(Order.id)).scalars().all()
    assert free.total == 0 and free.pay_method == 'manual' and free.device.machine_id == m1.id and free.status == 'delivered'
    assert paid.total > 0 and paid.pay_method == 'balance' and paid.device.machine_id == m2.id
    assert buyer(db).balance == 50000 - paid.total
    # a machine that is already rented cannot be given again
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='give_machine', machine_id=str(m1.id), months='1', charge='free',
                          remark='again')


# ---------- automatic renewal and late pre-orders ----------

def test_auto_renew_from_the_balance_and_the_failure_mail(client, db):
    signup(client, db)
    add_machine(db)
    topup(client, 20000)
    client.post('/api/orders', json=dict(M4, months=1, pay_method='balance'))
    dev = db.execute(select(Device)).scalar_one()
    assert client.post('/api/devices/%d/auto-renew' % dev.id, json={'enabled': True}).json()['auto_renew'] is True
    dev = db.execute(select(Device)).scalar_one()
    end = now() + timedelta(hours=20)
    dev.ends_at = end
    db.commit()
    assert tasks.maintenance()['renewed'] == 1
    db.expire_all()
    dev = db.execute(select(Device)).scalar_one()
    assert dev.ends_at > end + timedelta(days=27)
    assert db.execute(select(func_count(Order)).where(Order.kind == 'renew', Order.status == 'delivered')).scalar() == 1
    # next time the money is gone: the customer is told, and not again for 12 hours
    u = buyer(db)
    dev.ends_at = now() + timedelta(hours=20)
    db.commit()
    db.execute(text('UPDATE users SET balance = 0 WHERE id = :i'), {'i': u.id})
    db.commit()
    assert tasks.maintenance()['renewed'] == 0
    assert tasks.maintenance()['renewed'] == 0
    db.expire_all()
    assert len(db.execute(select(OutMail).where(OutMail.kind == 'autorenew')).scalars().all()) == 1


def func_count(model):
    from sqlalchemy import func
    return func.count(model.id)


def test_late_preorder_gets_an_apology_once(client, db):
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    client.post('/api/dev/pay/' + no)
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    o.deadline_at = now() - timedelta(minutes=5)
    db.commit()
    tasks.maintenance()
    tasks.maintenance()
    db.expire_all()
    assert len(db.execute(select(OutMail).where(OutMail.kind == 'late')).scalars().all()) == 1


# ---------- database safeguards ----------

def test_balance_cannot_go_below_the_credit_line(db):
    db.add(User(email='x@example.com', password_hash='x', balance=-100, credit_limit=0))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_audit_log_is_append_only(db):
    db.add(AuditLog(action='test', target='x'))
    db.commit()
    with pytest.raises(DBAPIError):
        db.execute(text("UPDATE audit_log SET detail = 'changed'"))
    db.rollback()
    with pytest.raises(DBAPIError):
        db.execute(text('DELETE FROM audit_log'))
    db.rollback()


# ---------- admin roles ----------

def test_admin_roles_limit_what_each_admin_can_do(client, db):
    signup(client, db)
    u = buyer(db)
    as_admin(client, db)
    boss = db.execute(select(User).where(User.email == 'boss@minibay.test')).scalar_one()
    assert 'err=' in post(client, '/admin/users/%d' % boss.id, action='set_role', admin_role='support')   # not yourself
    boss.admin_role = 'support'
    db.commit()
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='adjust', amount='5', note='x')
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='discount', rent_pct='5', ai_pct='0')
    assert 'ok=' in post(client, '/admin/users/%d' % u.id, action='profile', note='called the customer', lang='en', contact='')
    boss.admin_role = 'finance'
    db.commit()
    assert 'ok=' in post(client, '/admin/users/%d' % u.id, action='adjust', amount='5', note='goodwill')
    m = add_machine(db)
    machine_path = '/admin/machines/%d' % m.id
    assert client.get(machine_path).status_code == 403
    token = csrf(client, '/admin/users/%d' % u.id)
    response = client.post(machine_path, data={'csrf': token, 'label': 'X', 'status': 'maintenance'}, follow_redirects=False)
    assert 'err=' in response.headers['location']
