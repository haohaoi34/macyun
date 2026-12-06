"""Back office: API applications, balance adjustments, credit lines, top-ups, Telegram notifications."""
import json

import pytest
from sqlalchemy import select

from app import notify, payments, store
from app.models import ApiApplication, BalanceTxn, Order, OutMail, TgMessage, TgRecipient, TopUp, User
from test_api_v1 import SKU, bearer, make_key, topup
from test_flow import M4, add_machine, admin_login, csrf, signup


def apply_for_api(client):
    r = client.post('/api/developer/apply', json={'company': 'Acme', 'use_case': 'Start build machines for our nightly iOS builds.',
                                                  'volume': '6-20', 'lang': 'fr'})
    assert r.status_code == 200, r.text


def test_api_application_review_and_mail(client, db):
    signup(client, db)
    apply_for_api(client)
    client.post('/api/auth/logout')
    admin_login(client, db)
    page = client.get('/admin/api')
    assert 'buyer@example.com' in page.text and 'nightly iOS builds' in page.text and '6–20 台' in page.text
    t = csrf(client, '/admin/api')
    r = client.post('/admin/api/1', data={'csrf': t, 'action': 'reject', 'note': ''})
    assert '拒绝时请写明原因' in r.text
    r = client.post('/admin/api/1', data={'csrf': t, 'action': 'approve', 'note': 'Bienvenue !'})
    assert '已批准' in r.text
    db.expire_all()
    assert db.execute(select(User).where(User.email == 'buyer@example.com')).scalar_one().api_access == 'approved'
    mail = db.execute(select(OutMail).where(OutMail.kind == 'api_approved')).scalar_one()
    assert mail.subject == 'Votre accès à l’API macyun est validé' and 'Bienvenue !' in mail.body and '/fr/account/?tab=api' in mail.body
    assert client.post('/admin/api/1', data={'csrf': t, 'action': 'reject', 'note': 'x'}).text.count('已经处理过了') == 1


def test_rejection_allows_a_new_application(client, db):
    signup(client, db)
    apply_for_api(client)
    a = db.execute(select(ApiApplication)).scalar_one()
    client.post('/api/auth/logout')
    admin_login(client, db)
    t = csrf(client, '/admin/api')
    client.post('/admin/api/%d' % a.id, data={'csrf': t, 'action': 'reject', 'note': 'Please describe the workload.'})
    client.post('/admin/logout', data={'csrf': t})
    client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'})
    d = client.get('/api/developer').json()
    assert d['access'] == 'rejected' and d['application']['note'] == 'Please describe the workload.'
    apply_for_api(client)
    assert client.get('/api/developer').json()['access'] == 'pending'


def test_admin_balance_credit_and_api_controls(client, db):
    signup(client, db)
    u = db.execute(select(User)).scalar_one()
    u.api_access = 'approved'
    db.commit()
    key = make_key(client)
    client.post('/api/auth/logout')
    admin_login(client, db)
    url = '/admin/users/%d' % u.id
    t = csrf(client, url)
    assert '请填写调整原因' in client.post(url, data={'csrf': t, 'action': 'adjust', 'amount': '50', 'note': ''}).text
    assert '请填写调整金额' in client.post(url, data={'csrf': t, 'action': 'adjust', 'amount': '1.234', 'note': 'x'}).text
    r = client.post(url, data={'csrf': t, 'action': 'adjust', 'amount': '50', 'note': '线下转账'})
    assert '余额已调整为 $50.00' in r.text
    assert '欠费额度已设为 $300.00' in client.post(url, data={'csrf': t, 'action': 'credit', 'credit_limit': '300'}).text
    assert '欠费额度请填写' in client.post(url, data={'csrf': t, 'action': 'credit', 'credit_limit': '-1'}).text
    db.expire_all()
    u = db.get(User, u.id)
    assert (u.balance, u.credit_limit) == (5000, 30000)
    txn = db.execute(select(BalanceTxn)).scalar_one()
    assert txn.kind == 'adjust' and txn.note == '线下转账' and txn.actor_id is not None
    # suspending API access stops the keys at once; restoring brings them back
    client.post(url, data={'csrf': t, 'action': 'api_suspend'})
    assert client.get('/api/v1/account', headers=bearer(key)).json()['error'] == 'api_suspended'
    client.post(url, data={'csrf': t, 'action': 'api_restore'})
    assert client.get('/api/v1/account', headers=bearer(key)).json()['available'] == 35000
    client.post(url, data={'csrf': t, 'action': 'revoke_key', 'key_id': '1'})
    assert client.get('/api/v1/account', headers=bearer(key)).json()['error'] == 'invalid_key'
    for path in ('/admin/billing', '/admin/billing?view=topups', '/admin/billing?view=ledger', '/admin/api?status=all', '/admin/notify', url, '/admin/'):
        assert client.get(path).status_code == 200, path


def test_manual_topup_confirmation(client, db):
    signup(client, db)
    no = client.post('/api/wallet/topups', json={'amount': 2000}).json()['no']
    client.post('/api/auth/logout')
    admin_login(client, db)
    t = csrf(client, '/admin/billing?view=topups')
    assert '请填写核对依据' in client.post('/admin/topups/' + no, data={'csrf': t, 'action': 'mark_paid', 'remark': ''}).text
    assert '余额已增加 $20.00' in client.post('/admin/topups/' + no, data={'csrf': t, 'action': 'mark_paid', 'remark': '2026120322001'}).text
    assert '不能手动确认' in client.post('/admin/topups/' + no, data={'csrf': t, 'action': 'mark_paid', 'remark': 'again'}).text
    db.expire_all()
    assert db.execute(select(User).where(User.role == 'user')).scalar_one().balance == 2000


@pytest.mark.parametrize('flow', ['manual_first', 'gateway_first', 'same_order'])
def test_manual_and_gateway_confirmation_share_one_receipt(client, db, epay_gateway, flow):
    trade = 'BANK-' + '7' * 64
    epay_gateway['trade_no'] = trade
    store.put(db, 'epay_gateway', 'https://pay.example.test/')
    store.put(db, 'epay_pid', '1001')
    store.put(db, 'epay_key', 'merchantkey')
    db.commit()
    signup(client, db)
    manual = client.post('/api/wallet/topups', json={'amount': 2000}).json()['no']
    gateway_no = manual if flow == 'same_order' else client.post('/api/wallet/topups', json={'amount': 2000}).json()['no']
    gateway_order = db.scalar(select(TopUp).filter_by(no=gateway_no))
    money = '%d.%02d' % divmod(gateway_order.amount_cny, 100)
    admin_login(client, db)
    form = {'csrf': csrf(client, '/admin/billing?view=topups'), 'action': 'mark_paid', 'remark': trade}
    if flow != 'gateway_first':
        assert '余额已增加' in client.post('/admin/topups/' + manual, data=form).text
    receipt = payments._receive(db, 'alipay', '1001', gateway_no, trade, {'money': money})
    assert payments.settle_receipt(db, receipt)
    if flow == 'gateway_first':
        assert '该外部交易号已属于另一笔付款' in client.post('/admin/topups/' + manual, data=form).text
    db.refresh(receipt)
    if flow == 'manual_first':
        assert (receipt.state, receipt.reason) == ('review', 'trade_already_credited_manually')
    else:
        assert receipt.state == 'applied'
    assert db.scalars(select(BalanceTxn).filter_by(kind='topup')).one().amount == 2000


def test_refund_of_balance_order_goes_back_to_balance(client, db):
    signup(client, db)
    add_machine(db)
    topup(client, 10000)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='balance')).json()['no']
    client.post('/api/auth/logout')
    admin_login(client, db)
    t = csrf(client, '/admin/orders/' + no)
    page = client.get('/admin/orders/' + no).text
    assert '账户余额' in page and '实收人民币' not in page
    client.post('/admin/orders/' + no, data={'csrf': t, 'action': 'refund', 'remark': '客户取消'})
    db.expire_all()
    assert db.execute(select(User).where(User.role == 'user')).scalar_one().balance == 10000
    assert [x.kind for x in db.execute(select(BalanceTxn).order_by(BalanceTxn.id)).scalars()] == ['topup', 'charge', 'refund']


def test_telegram_messages_for_orders(client, db, monkeypatch):
    store.put(db, 'tg_token', '123:ABC')
    db.add(TgRecipient(chat_id='-1001', label='运营群', events=['order', 'renew', 'stock', 'alert'], enabled=True))
    db.add(TgRecipient(chat_id='42', label='老板', events=['topup'], enabled=True))
    db.add(TgRecipient(chat_id='43', label='停用的', events=list(notify.EVENTS), enabled=False))
    db.commit()
    signup(client, db)
    u = db.execute(select(User).where(User.role == 'user')).scalar_one()
    u.api_access, u.contact = 'approved', 'tg: @buyer<b>'
    db.commit()
    key = make_key(client)
    topup(client, 50000)
    add_machine(db)
    # in stock, through the API, paid from the balance
    client.post('/api/v1/orders', json={'sku': SKU, 'months': 3}, headers=dict(bearer(key), **{'Idempotency-Key': 'tg-1'}))
    # out of stock, on the website, with USDT (simulated payment in development)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='usdt')).json()['no']
    client.post('/api/dev/pay/' + no)
    msgs = db.execute(select(TgMessage).order_by(TgMessage.id)).scalars().all()
    assert ('-1001', 'alert') in [(m.chat_id, m.event) for m in msgs]          # the only M4 is gone: restock alert
    msgs = [m for m in msgs if m.event != 'alert']
    assert [(m.chat_id, m.event) for m in msgs] == [('42', 'topup'), ('-1001', 'order'), ('-1001', 'order')]
    api_msg, web_msg = msgs[1].text, msgs[2].text
    assert '有现货，已自动开通' in api_msg and '已分配机器 TPE-01' in api_msg and '账户余额' in api_msg and 'API · 密钥「ci」' in api_msg
    assert '3 个月（季付）' in api_msg and '10 核 CPU / 10 核 GPU · 16GB 内存 · 256GB 固态' in api_msg
    assert '@buyer&lt;b&gt;' in api_msg                                  # customer text is escaped
    assert '无现货，需要备货' in web_msg and '最晚' in web_msg and '加密货币 USDT' in web_msg and '下单方式：网站' in web_msg
    # the machine arrives: the pre-order gets it and the group hears about it
    from app import fulfill
    add_machine(db, 'TPE-02')
    fulfill.serve_preorders(db)
    db.commit()
    assert db.execute(select(TgMessage).where(TgMessage.event == 'stock')).scalar_one().chat_id == '-1001'
    # delivery through the Bot API
    sent = []
    monkeypatch.setattr(notify, 'call', lambda token, method, payload=None, timeout=10: sent.append((token, method, payload)) or {})
    assert notify.deliver(db) == 6                                              # 4 above + 2 restock alerts
    db.commit()
    assert sent[0][0] == '123:ABC' and sent[0][1] == 'sendMessage' and sent[0][2]['parse_mode'] == 'HTML'


def test_telegram_failures_retry_then_stop(db, monkeypatch):
    store.put(db, 'tg_token', '123:ABC')
    db.add(TgMessage(chat_id='1', event='order', text='x'))
    db.commit()

    def boom(*a, **k):
        raise notify.TgError('Forbidden: bot was blocked by the user (123:ABC)')
    monkeypatch.setattr(notify, 'call', boom)
    for _ in range(5):
        m = db.execute(select(TgMessage)).scalar_one()
        m.sent_at = None                                              # skip the wait between attempts
        notify.deliver(db)
    db.commit()
    m = db.execute(select(TgMessage)).scalar_one()
    assert m.status == 'failed' and m.attempts == 5 and '123:ABC' not in m.error


def test_admin_telegram_page(client, db, monkeypatch):
    calls = []

    def fake(token, method, payload=None, timeout=10):
        calls.append((method, payload))
        if method == 'getMe':
            return {'username': 'macyun_bot'}
        if method == 'getUpdates':
            return [{'message': {'chat': {'id': -100777, 'type': 'supergroup', 'title': '运营 & 客服'}}}]
        return {}
    monkeypatch.setattr(notify, 'call', fake)
    admin_login(client, db)
    t = csrf(client, '/admin/notify')
    assert '格式不对' in client.post('/admin/notify', data={'csrf': t, 'action': 'token', 'tg_token': 'nope'}).text
    assert '已连接机器人 @macyun_bot' in client.post('/admin/notify', data={'csrf': t, 'action': 'token', 'tg_token': '123:ABC'}).text
    page = client.post('/admin/notify', data={'csrf': t, 'action': 'discover'}).text
    assert '-100777' in page and '运营 &amp; 客服' in page
    assert 'Chat ID 应该是' in client.post('/admin/notify', data={'csrf': t, 'action': 'add', 'label': 'x', 'chat_id': 'abc', 'ev_order': 'on'}).text
    r = client.post('/admin/notify', data={'csrf': t, 'action': 'add', 'label': '运营群', 'chat_id': '-100777', 'ev_order': 'on', 'ev_alert': 'on'})
    assert '已保存接收人' in r.text
    r = client.post('/admin/notify', data={'csrf': t, 'action': 'test', 'rid': '1'})
    assert '测试消息已发送' in r.text and calls[-1][1]['chat_id'] == '-100777'
    db.expire_all()
    assert db.execute(select(TgRecipient)).scalar_one().events == ['order', 'alert']
    assert store.get(db, 'tg_token') == '123:ABC' and '123:ABC' not in client.get('/admin/notify').text


def test_every_language_renders_the_new_emails(client, db):
    from app import mailer
    from app.mail_texts import T
    from app.models import now
    signup(client, db)
    u = db.execute(select(User)).scalar_one()
    a = ApiApplication(user_id=u.id, use_case='x' * 30, lang='en', review_note='Note')
    a.user = u
    db.add(a)
    for lang in T:
        a.lang = u.lang = lang
        mailer.send_api_decision(db, a, True)
        mailer.send_api_decision(db, a, False)
        u.credit_limit, u.balance = 5000, -1234
        mailer.send_overdue(db, u, now())
    db.flush()
    mails = db.execute(select(OutMail).where(OutMail.kind.in_(('api_approved', 'api_rejected', 'overdue')))).scalars().all()
    assert len(mails) == 3 * len(T)
    for m in mails:
        assert '{' not in m.body and '{' not in m.subject, m.body
    db.rollback()
