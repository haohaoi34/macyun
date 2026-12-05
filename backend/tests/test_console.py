"""The upgraded consoles: the customer's account centre (/api/overview, device names and load, two-step sign-in,
sessions, receipts in bulk, unread replies, mail preferences) and the back office's operations screen (wall-screen
accounts, money-free data, to-do, search, theme, machine charts, the hourly roll-up)."""
import json
import time
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app import console, fleet, mailer, totp
from app.models import AuditLog, Device, MachineMetric, MachineMetricHourly, OutMail, Session, Ticket, TicketMessage, User, now
from app.security import hash_password

from test_features import as_admin, buyer, post
from test_flow import M4, add_machine, csrf, last_code, signup


def rent(client, db, months=1):
    """The signed-in customer rents the Mac added by add_machine and pays: returns the order number."""
    no = client.post('/api/orders', json=dict(M4, months=months, pay_method='alipay')).json()['no']
    assert client.post('/api/dev/pay/' + no).status_code == 200
    return no


def device_of(db, user):
    db.expire_all()
    return db.execute(select(Device).where(Device.user_id == user.id)).scalars().first()


def other_client():
    from app.main import app
    c = TestClient(app)
    c.headers.update({'X-MB': '1'})
    return c


def code_now(secret, ahead=0):
    return totp.code_at(secret, int(time.time() // 30) + ahead)


def turn_on_two_step(client, db):
    """Switches on two-step sign-in for the signed-in customer: returns (secret, recovery codes)."""
    st = client.get('/api/me/2fa').json()
    assert st['enabled'] is False and st['qr'].startswith('data:image/svg+xml;base64,')
    secret = st['secret'].replace(' ', '')
    assert client.post('/api/me/2fa/enable', json={'code': code_now(secret), 'password': 'wrong-pass'}).json()['error'] == 'bad_password'
    assert client.post('/api/me/2fa/enable', json={'code': '000000', 'password': 'goodpass123'}).json()['error'] == 'bad_otp'
    r = client.post('/api/me/2fa/enable', json={'code': code_now(secret), 'password': 'goodpass123'})
    assert r.status_code == 200, r.text
    codes = r.json()['recovery_codes']
    assert len(codes) == 10 and len(set(codes)) == 10
    return secret, codes


# ---------- the account centre ----------

def test_overview_spend_and_balance_history(client, db):
    signup(client, db)
    add_machine(db)
    no = rent(client, db, months=3)
    ov = client.get('/api/overview').json()
    assert len(ov['devices']) == 1 and ov['devices'][0]['status'] == 'active'
    assert any(a['type'] == 'ordered' and a['no'] == no for a in ov['activity'])
    months = client.get('/api/spend').json()['months']
    assert len(months) == 12 and months[-1]['amount'] > 0
    h = client.get('/api/wallet/history').json()
    assert 'start' in h and isinstance(h['points'], list)
    client.cookies.clear()
    assert client.get('/api/overview').status_code == 401


def test_a_customer_names_their_mac_and_sees_its_load_only_since_their_rental(client, db):
    signup(client, db)
    m = add_machine(db)
    rent(client, db)
    d = device_of(db, buyer(db))
    r = client.patch('/api/devices/%d' % d.id, json={'name': '  <b>构建机</b>  '})
    assert r.status_code == 200 and r.json()['nickname'] == 'b构建机/b'
    assert client.patch('/api/devices/%d' % d.id, json={'name': ''}).json()['nickname'] is None
    # load from before the rental (an earlier tenant) is never shown
    t = now()
    d.starts_at = t - timedelta(hours=2)
    db.add_all([MachineMetric(machine_id=m.id, at=t - timedelta(hours=5), cpu=99, mem=99, disk=50, rx=1, tx=1),
                MachineMetric(machine_id=m.id, at=t - timedelta(minutes=30), cpu=20, mem=40, disk=50, rx=100, tx=50)])
    db.commit()
    r = client.get('/api/devices/%d/metrics?range=24h' % d.id).json()
    assert r['range'] == '24h' and len(r['points']) == 1 and r['points'][0][1] == 20
    assert all(p[0] >= int(d.starts_at.timestamp()) - r['step'] for p in r['points'])
    # nobody else's Mac
    signup(client, db, email='other@example.com')
    assert client.get('/api/devices/%d/metrics' % d.id).status_code == 404
    assert client.patch('/api/devices/%d' % d.id, json={'name': 'mine'}).status_code == 404


def test_two_step_sign_in_with_the_app_and_with_recovery_codes(client, db):
    signup(client, db)
    secret, codes = turn_on_two_step(client, db)
    assert client.get('/api/me').json()['totp'] is True
    db.expire_all()
    u = buyer(db)
    assert u.totp_enabled and codes[0] not in (u.recovery_codes or '')      # only digests are stored
    assert db.execute(select(OutMail).where(OutMail.to == u.email, OutMail.kind == 'totp')).scalars().first()
    client.cookies.clear()
    login = lambda **x: client.post('/api/auth/login', json=dict(email='buyer@example.com', password='goodpass123', **x))
    r = login()
    assert r.status_code == 401 and r.json()['error'] == 'otp_required'
    assert client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'nope-nope1'}).json()['error'] == 'bad_login'
    assert login(otp='123456').json()['error'] == 'bad_otp'
    assert login(otp=codes[0].upper()).status_code == 200              # recovery codes ignore case
    assert client.get('/api/me/2fa').json()['recovery_left'] == 9
    client.cookies.clear()
    assert login(otp=codes[0]).json()['error'] == 'bad_otp'            # each recovery code works once
    assert login(otp=code_now(secret, 1)).status_code == 200
    db.expire_all()
    assert db.execute(select(AuditLog).where(AuditLog.action == 'user_2fa_failed')).scalars().first()
    # new recovery codes, then off again
    r = client.post('/api/me/2fa/recovery', json={'password': 'goodpass123', 'code': codes[1]})
    assert r.status_code == 200 and len(r.json()['recovery_codes']) == 10
    assert client.post('/api/me/2fa/disable', json={'password': 'goodpass123', 'code': codes[2]}).json()['error'] == 'bad_otp'
    new = r.json()['recovery_codes']
    assert client.post('/api/me/2fa/disable', json={'password': 'goodpass123', 'code': new[0]}).json() == {'enabled': False}
    client.cookies.clear()
    assert login().status_code == 200


def test_a_password_reset_also_asks_for_the_second_step(client, db):
    signup(client, db)
    secret, codes = turn_on_two_step(client, db)
    client.cookies.clear()
    from app import ratelimit
    ratelimit._hits.clear()                          # one code per address per minute: signing up just sent one
    assert client.post('/api/auth/code', json={'email': 'buyer@example.com', 'purpose': 'reset', 'lang': 'de'}).status_code == 200
    code, _ = last_code(db, 'buyer@example.com')
    body = {'email': 'buyer@example.com', 'code': code, 'password': 'newpass12345'}
    assert client.post('/api/auth/reset', json=body).json()['error'] == 'otp_required'
    assert client.post('/api/auth/reset', json=dict(body, otp='999999')).json()['error'] == 'bad_otp'
    r = client.post('/api/auth/reset', json=dict(body, otp=codes[3]))        # the e-mailed code was not used up above
    assert r.status_code == 200, r.text
    client.cookies.clear()
    assert client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'newpass12345', 'otp': codes[4]}).status_code == 200


def test_signed_in_devices_can_be_listed_and_signed_out(client, db):
    signup(client, db)
    c2 = other_client()
    assert c2.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'},
                   headers={'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) Safari/604.1'}).status_code == 200
    s = client.get('/api/me/sessions').json()['sessions']
    assert len(s) == 2 and sum(1 for x in s if x['current']) == 1
    other = [x for x in s if not x['current']][0]
    assert len(other['id']) == 16 and 'iPhone' in other['agent']
    assert client.post('/api/me/sessions/%s/revoke' % ('0' * 16)).status_code == 404
    assert client.post('/api/me/sessions/%s/revoke' % other['id']).json() == {'ok': True}
    assert c2.get('/api/me').status_code == 401
    assert client.get('/api/me').status_code == 200
    c2.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'})
    assert client.post('/api/me/sessions/revoke-others').json() == {'ok': True, 'signed_out': 1}
    assert c2.get('/api/me').status_code == 401 and client.get('/api/me').status_code == 200


def test_several_receipts_print_as_one_page(client, db):
    signup(client, db)
    add_machine(db)
    add_machine(db, label='TPE-02')
    rent(client, db)
    rent(client, db)
    nos = [i['no'] for i in client.get('/api/invoices').json()['invoices']]
    assert len(nos) == 2
    page = client.get('/api/invoices/print?' + '&'.join('no=' + n for n in nos))
    assert page.status_code == 200 and all(n in page.text for n in nos) and 'break-after:page' in page.text
    assert "script-src 'sha256-" in page.headers['content-security-policy']
    assert client.get('/api/invoices/print').status_code == 404
    signup(client, db, email='other@example.com')
    assert client.get('/api/invoices/print?no=' + nos[0]).status_code == 404


def test_replies_from_staff_show_as_unread_until_opened(client, db):
    signup(client, db)
    r = client.post('/api/tickets', json={'category': 'other', 'body': 'Hello, a question about my bill.'})
    no = r.json()['ticket']['no']
    assert client.get('/api/tickets').json()['tickets'][0]['unread'] is False
    t = db.execute(select(Ticket).where(Ticket.no == no)).scalar_one()
    db.add(TicketMessage(ticket_id=t.id, staff=True, body='Answered.'))
    t.status = 'answered'
    db.commit()
    assert client.get('/api/tickets').json()['tickets'][0]['unread'] is True
    assert client.post('/api/tickets/%s/seen' % no).json() == {'ok': True}
    assert client.get('/api/tickets').json()['tickets'][0]['unread'] is False


def test_optional_mails_follow_the_customers_choice(client, db):
    signup(client, db)
    me = client.get('/api/me').json()
    assert me['notify'] == {'expiry': True, 'signin': True, 'service': True}
    r = client.patch('/api/me', json={'notify': {'signin': False}})
    assert r.json()['notify'] == {'expiry': True, 'signin': False, 'service': True}
    db.expire_all()
    u = buyer(db)
    assert not mailer.wants(u, 'signin') and mailer.wants(u, 'expiry')
    # a sign-in from a new network: no mail now
    db.query(Session).filter(Session.user_id == u.id).delete()
    db.commit()
    client.cookies.clear()
    before = db.execute(select(OutMail).where(OutMail.kind == 'signin')).scalars().all()
    assert client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'},
                       headers={'X-Forwarded-For': '198.51.100.23'}).status_code == 200
    db.expire_all()
    assert db.execute(select(OutMail).where(OutMail.kind == 'signin')).scalars().all() == before


# ---------- the back office ----------

def screen_user(db, ips=None):
    u = User(email='wall@minibay.test', password_hash=hash_password('wallpass12'), role='admin', admin_role='screen', lang='zh-CN',
             admin_ips=ips)
    db.add(u)
    db.commit()
    return u


def test_a_wall_screen_account_works_only_from_its_addresses_and_only_shows_the_screen(client, db):
    as_admin(client, db)
    u = screen_user(db)
    assert 'err=' in post(client, '/admin/users/%d#screen' % u.id, action='screen_ips', admin_ips='not-an-ip')
    assert 'ok=' in post(client, '/admin/users/%d' % u.id, action='screen_ips', admin_ips='203.0.113.0/24, 198.51.100.9')
    db.expire_all()
    assert db.get(User, u.id).admin_ips == '203.0.113.0/24,198.51.100.9'
    wall = other_client()
    sign_in = lambda ip: wall.post('/admin/login', data={'email': 'wall@minibay.test', 'password': 'wallpass12'},
                                   headers={'X-Forwarded-For': ip}, follow_redirects=False)
    r = sign_in('192.0.2.50')
    assert r.status_code != 303 or '/admin/login' in r.headers.get('location', '')
    assert db.execute(select(AuditLog).where(AuditLog.action == 'screen_ip_refused')).scalars().first()
    assert sign_in('203.0.113.77').status_code == 303
    h = {'X-Forwarded-For': '203.0.113.77'}
    assert wall.get('/admin/screen', headers=h).status_code == 200
    assert wall.get('/admin/api/screen?scene=fleet', headers=h).status_code == 200
    r = wall.get('/admin/orders', headers=h, follow_redirects=False)
    assert r.status_code in (302, 303) and r.headers['location'].startswith('/admin/screen')
    assert wall.get('/admin/users/%d' % u.id, headers=h, follow_redirects=False).status_code in (302, 303)
    # from another address the session stops working
    assert wall.get('/admin/api/screen', headers={'X-Forwarded-For': '192.0.2.50'}, follow_redirects=False).status_code != 200
    # only the owner may change the addresses
    user_path = '/admin/users/%d' % u.id
    token = csrf(client, user_path)
    boss = db.execute(select(User).where(User.email == 'boss@minibay.test')).scalar_one()
    boss.admin_role = 'support'
    db.commit()
    r = client.post(user_path, data={'action': 'screen_ips', 'admin_ips': '203.0.113.1', 'csrf': token},
                    follow_redirects=False)
    assert r.status_code == 403
    db.expire_all()
    assert db.get(User, u.id).admin_ips == '203.0.113.0/24,198.51.100.9'


def test_screen_data_masks_customers_and_can_leave_every_amount_out(client, db):
    signup(client, db, email='alice.wonder@example.com')
    add_machine(db)
    rent(client, db, months=3)
    as_admin(client, db)
    console._cache.clear()
    for scene in ('overview', 'fleet', 'business'):
        r = client.get('/admin/api/screen?scene=' + scene)
        assert r.status_code == 200 and r.headers['cache-control'].startswith('no-store')
        assert 'alice.wonder@example.com' not in r.text
    data = client.get('/admin/api/screen?scene=overview').json()
    assert data['money'] is True and 'a***@example.com' in json.dumps(data, ensure_ascii=False)
    free = client.get('/admin/api/screen?scene=business&money=0').json()
    assert free['money'] is False

    def amounts(x):
        if isinstance(x, dict):
            return [v for k, v in x.items() if k in console.MONEY_KEYS and isinstance(v, (int, float))] + sum((amounts(v) for v in x.values()), [])
        if isinstance(x, list):
            return sum((amounts(v) for v in x), [])
        return []
    assert amounts(free) == [] and amounts(client.get('/admin/api/screen?scene=business').json())
    page = client.get('/admin/screen?wall=1&money=0')
    assert page.status_code == 200 and 'unsafe-inline' not in page.headers['content-security-policy'].split('script-src')[1].split(';')[0]


def test_todo_search_and_white_theme(client, db):
    signup(client, db)
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1, pay_method='alipay')).json()['no']
    as_admin(client, db)
    assert client.get('/admin/todo').status_code == 200
    res = client.get('/admin/api/search?q=' + no).json()['results']
    assert res and res[0]['href'] == '/admin/orders/' + no
    assert client.get('/admin/api/search?q=b').json()['results'] == []
    assert any(x['href'].startswith('/admin/users/') for x in client.get('/admin/api/search?q=buyer@').json()['results'])
    assert no in client.get('/admin/search?q=' + no).text
    page = client.get('/admin/')
    assert '<meta name="color-scheme" content="light">' in page.text and '/admin/theme' not in page.text
    assert client.post('/admin/theme', data={'theme': 'dark'}, follow_redirects=False).status_code in (403, 404, 405)


def test_machine_charts_use_the_hourly_roll_up_for_long_ranges(client, db):
    m = add_machine(db)
    t = now().replace(minute=0, second=0, microsecond=0)
    for h in (5, 4, 3):
        for k in range(3):
            db.add(MachineMetric(machine_id=m.id, at=t - timedelta(hours=h) + timedelta(minutes=10 * k), cpu=10 * k, mem=50, disk=40,
                                 rx=1000, tx=500))
    db.commit()
    fleet.rollup(db)
    fleet.rollup(db)                                 # running twice changes nothing
    db.expire_all()
    rows = db.execute(select(MachineMetricHourly).where(MachineMetricHourly.machine_id == m.id)).scalars().all()
    assert len(rows) == 3 and all(r.samples == 3 and r.cpu == 10 and r.cpu_max == 20 for r in rows)
    as_admin(client, db)
    for rng in ('1h', '24h', '7d', '30d', '90d'):
        r = client.get('/admin/api/machines/%d/metrics?range=%s' % (m.id, rng))
        assert r.status_code == 200, rng
    long = client.get('/admin/api/machines/%d/metrics?range=30d' % m.id).json()
    assert long['points']
    assert client.get('/admin/api/machines/99999/metrics').status_code == 404


def test_support_switches_off_a_customers_two_step_only_with_a_reason(client, db):
    signup(client, db)
    turn_on_two_step(client, db)
    u = buyer(db)
    as_admin(client, db)
    page = client.get('/admin/users/%d' % u.id).text
    assert 'reset_2fa' in page and '剩 10 个恢复码' in page
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='reset_2fa', reason='')
    assert 'ok=' in post(client, '/admin/users/%d' % u.id, action='reset_2fa', reason='工单 T1 里核对了最近两笔付款')
    db.expire_all()
    u = buyer(db)
    assert not u.totp_enabled and u.totp_secret is None and u.recovery_codes is None
    assert not db.execute(select(Session).where(Session.user_id == u.id, Session.kind == 'user')).scalars().first()
    assert db.execute(select(AuditLog).where(AuditLog.action == 'user_2fa_reset')).scalars().first().detail.startswith('工单 T1')
    assert len(db.execute(select(OutMail).where(OutMail.to == u.email, OutMail.kind == 'totp')).scalars().all()) == 2
    assert 'err=' in post(client, '/admin/users/%d' % u.id, action='reset_2fa', reason='again please')   # already off


def test_upgraded_back_office_pages_render(client, db, monkeypatch):
    from app import monitor
    from app.config import settings

    signup(client, db)
    add_machine(db)
    no = rent(client, db)
    u = buyer(db)
    d = device_of(db, u)
    as_admin(client, db)
    monkeypatch.setattr(settings, 'run_tasks', True)
    monkeypatch.setitem(monitor._state, 'worker_at', monitor.time.monotonic())
    screen_user(db, ips='203.0.113.5')
    wall = db.execute(select(User).where(User.email == 'wall@minibay.test')).scalar_one()
    for path in ('/admin/', '/admin/?scene=fleet', '/admin/?scene=business', '/admin/screen', '/admin/screen?wall=1&scene=fleet',
                 '/admin/todo', '/admin/search?q=buyer', '/admin/stock', '/admin/fleet', '/admin/orders?status=delivered&q=MB',
                 '/admin/users?status=active', '/admin/devices', '/admin/machines', '/admin/orders/' + no, '/admin/devices/%d' % d.id,
                 '/admin/users/%d' % u.id, '/admin/users/%d' % wall.id, '/admin/machines/%d' % d.machine_id):
        r = client.get(path)
        assert r.status_code == 200, path
        assert '<script>' not in r.text and ' onclick=' not in r.text, path
    assert '时间线' in client.get('/admin/orders/' + no).text
    assert 'class="sortable" data-select="orders"' in client.get('/admin/orders').text
    assert '允许登录的地址' in client.get('/admin/users/%d' % wall.id).text
    assert 'chip' in client.get('/admin/orders?status=delivered').text
