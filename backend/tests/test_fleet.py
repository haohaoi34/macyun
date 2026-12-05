"""Fleet agent: registration, heartbeats, jobs, the rental life cycle (expiry locks, renewal unlocks), monitoring,
revenue and the back-office pages."""
import base64
import hashlib
from datetime import timedelta

from sqlalchemy import select

from app import fleet, fulfill, revenue, store, tasks
from app.models import AuditLog, Device, Machine, MachineJob, MachineMetric, Order, OutMail, now
from app.security import unseal

from test_flow import M4, add_machine, admin_login, csrf, signup

HW = """Hardware:

    Hardware Overview:

      Model Name: Mac mini
      Model Identifier: Mac16,10
      Chip: Apple M4
      Total Number of Cores: 10 (4 performance and 6 efficiency)
      Memory: 16 GB
      Serial Number (system): C02TEST0001
      Activation Lock Status: Disabled
"""
GPU = '      Total Number of Cores: 10'
KEY = 'mk_test-enrolment-key'


def enrol_key(db):
    store.put(db, 'agent_enroll_key', KEY)
    store.put(db, 'agent_enroll_key_until', (now() + timedelta(hours=1)).isoformat())
    db.commit()


def register(client, serial='C02TEST0001', hw=HW, key=KEY, **extra):
    data = dict(key=key, serial=serial, hw=hw, gpu_cores=GPU, disk_bytes='251000193024', mem_bytes=str(16 << 30),
                hostname='Mac-mini-A01', os='26.5 (25F71)', v=fleet.agent_script()[1])
    data.update(extra)
    return client.post('/api/agent/register', data=data, headers={'X-MB': ''})


def token_of(r):
    lines = dict(line.split(' ', 1) for line in r.text.strip().splitlines()[1:])
    return lines['token']


def beat(client, token, **fields):
    data = {'v': fleet.agent_script()[1], 'cpu': '12.5', 'gpu': '3', 'mem_used': str(8 << 30), 'mem_total': str(16 << 30),
            'disk_used': str(100 * 10 ** 9), 'disk_total': str(245 * 10 ** 9), 'rx': '1000000', 'tx': '500000', 'uptime': '3600',
            'load': '1.2 1.0 0.9', 'lan_ip': '192.168.1.20', 'hostname': 'Mac-mini-A01', 'os': '26.5', 'console': 'mac',
            'uu': 'running', 'sunlogin': 'installed', 'ssh': 'on'}
    data.update(fields)
    r = client.post('/api/agent/heartbeat', data=data, headers={'Authorization': 'Bearer ' + token, 'X-MB': ''})
    return r


def job_in(r):
    """(id, kind, args dict) of the job in a heartbeat answer, or None."""
    for line in r.text.splitlines():
        if line.startswith('job '):
            _, jid, kind, b = line.split(' ')
            text = base64.b64decode(b).decode() if b != '-' else ''
            args = {}
            for item in text.splitlines():
                k, _, v = item.partition('=')
                args.setdefault(k, []).append(v)
            return int(jid), kind, {k: v if len(v) > 1 else v[0] for k, v in args.items()}
    return None


def report(client, token, job, ok=True, **fields):
    data = {'job': str(job), 'ok': '1' if ok else '0', 'msg': fields.pop('msg', '')}
    data.update(fields)
    return client.post('/api/agent/result', data=data, headers={'Authorization': 'Bearer ' + token})


def provisioned_machine(client, db):
    """A Mac that registered and finished set-up: returns (machine, token)."""
    enrol_key(db)
    r = register(client)
    assert r.status_code == 200, r.text
    token = token_of(r)
    jid, kind, args = job_in(beat(client, token))
    assert kind == 'setup'
    report(client, token, jid, stage='partial', tenant_user='mac', tenant_password='Pw-Tenant-123', msg='已创建客户账户 mac')
    report(client, token, jid, uu_id='123456789', uu_code='UUCODE2345', access='open', msg='初始化完成')
    db.expire_all()
    return db.execute(select(Machine)).scalar_one(), token


# ---------- hardware ----------

def test_hardware_is_recognised():
    hw = fleet.parse_hw(HW, GPU, '500277792768', '')
    assert fleet.spec_of(hw) == ('Mac mini', 'M4', 10, 10, 16, 512)
    assert hw['serial'] == 'C02TEST0001' and hw['activation_lock'] is False and hw['hw_model'] == 'Mac16,10'
    assert [fleet.nominal_storage(b) for b in (251000193024, 500277792768, 1000555581440, 2001111162880, 4000000000000)] == [256, 512, 1024, 2048, 4096]
    assert fleet.parse_hw(HW.replace('Disabled', 'Enabled'))['activation_lock'] is True
    pro = fleet.parse_hw(HW.replace('Apple M4', 'Apple M5 Pro').replace('Cores: 10 (4', 'Cores: 15 (5').replace('16 GB', '24 GB'),
                         '  Total Number of Cores: 16', '500277792768')
    assert fleet.spec_of(pro) == ('Mac mini', 'M5 Pro', 15, 16, 24, 512) and fleet.sellable(fleet.spec_of(pro))


def test_scripts_are_served_with_matching_checksum(client):
    body = client.get('/api/agent/agent.sh')
    assert body.status_code == 200 and body.headers['x-agent-sha256'] == hashlib.sha256(body.content).hexdigest()
    inst = client.get('/api/agent/install.sh').text
    assert '__SERVER__' not in inst and 'http://testserver' in inst and body.headers['x-agent-sha256'] in inst


# ---------- registration and set-up ----------

def test_registration_needs_the_key(client, db):
    assert register(client).status_code == 403                      # no key configured yet
    enrol_key(db)
    r = register(client, key='wrong')
    assert r.status_code == 403 and r.text.startswith('error bad_key')
    r = register(client)
    assert r.status_code == 200 and r.text.startswith('ok')
    m = db.execute(select(Machine)).scalar_one()
    assert (m.model, m.chip, m.cpu, m.gpu, m.memory_gb, m.storage_gb) == ('Mac mini', 'M4', 10, 10, 16, 256)
    assert m.status == 'setup' and m.serial == 'C02TEST0001' and m.agent_token == fleet.digest(token_of(r))
    j = db.execute(select(MachineJob)).scalar_one()
    assert j.kind == 'setup' and j.reason == 'registered'


def test_setup_lists_the_machine_and_stores_credentials_encrypted(client, db):
    m, token = provisioned_machine(client, db)
    assert m.status == 'available' and m.access == 'open' and m.provisioned_at
    assert m.ssh_user == 'mac' and unseal(m.ssh_password) == 'Pw-Tenant-123' and m.ssh_password != 'Pw-Tenant-123'
    assert m.uu_code == '123456789' and unseal(m.uu_password) == 'UUCODE2345'
    j = db.execute(select(MachineJob)).scalar_one()
    assert j.status == 'done' and 'Pw-Tenant-123' not in str(j.result) and 'UUCODE2345' not in str(j.args)
    assert 'ssh_password' in j.result['changed']


def test_setup_job_carries_tenant_and_packages(client, db, tmp_path, monkeypatch):
    monkeypatch.setattr(fleet.settings, 'agent_packages_dir', str(tmp_path))
    (tmp_path / 'UURemote.dmg').write_bytes(b'not really a dmg')
    enrol_key(db)
    store.put(db, 'agent_pkg_uu', 'UURemote.dmg')
    store.put(db, 'agent_pkg_sunlogin', 'https://example.com/SunloginClient.dmg ' + 'ab' * 32)
    store.put(db, 'agent_tenant_user', 'renter')
    db.commit()
    token = token_of(register(client))
    jid, kind, args = job_in(beat(client, token))
    sha = hashlib.sha256(b'not really a dmg').hexdigest()
    assert args['tenant'] == 'renter' and args['tenant_admin'] == '0'          # standard account unless the admin ticks it
    assert args['pkg'] == ['uu|http://testserver/agent-files/UURemote.dmg|%s' % sha, 'sunlogin|https://example.com/SunloginClient.dmg|' + 'ab' * 32]
    assert job_in(beat(client, token)) is None                        # handed out once
    assert job_in(beat(client, token, busy='')) is None


def test_unknown_configuration_is_not_listed(client, db):
    enrol_key(db)
    token = token_of(register(client, hw=HW.replace('Memory: 16 GB', 'Memory: 64 GB')))
    jid, _, _ = job_in(beat(client, token))
    report(client, token, jid, uu_id='1', uu_code='X', access='open')
    db.expire_all()
    m = db.execute(select(Machine)).scalar_one()
    assert m.status == 'maintenance' and m.note


def test_reinstall_after_erase_keeps_the_record(client, db):
    m, token = provisioned_machine(client, db)
    m.status = 'recycle'
    db.commit()
    r = register(client)
    db.expire_all()
    m2 = db.execute(select(Machine)).scalar_one()
    assert m2.id == m.id and m2.status == 'setup' and m2.uu_password is None and m2.ssh_password is None
    assert beat(client, token).status_code == 401                     # the old installation's token is dead
    assert beat(client, token_of(r)).status_code == 200


# ---------- heartbeats and monitoring ----------

def test_heartbeat_stores_metrics_and_rates(client, db):
    m, token = provisioned_machine(client, db)
    t0 = now()
    db.execute(select(MachineMetric)).all()
    m.metrics = dict(m.metrics, at=(t0 - timedelta(seconds=30)).isoformat(), rx=1000000 - 3000000, tx=500000 - 300000)
    db.commit()
    beat(client, token, rx='1000000', tx='500000')
    db.expire_all()
    m = db.get(Machine, m.id)
    assert m.metrics['cpu'] == 12.5 and m.metrics['mem'] == 50.0 and round(m.metrics['disk']) == 41
    assert 90000 < m.metrics['rx_bps'] < 110000 and 9000 < m.metrics['tx_bps'] < 11000
    assert m.lan_ip == '192.168.1.20' and m.tools['uu'] == 'running' and m.console_user == 'mac'
    assert db.execute(select(MachineMetric)).scalars().first().cpu == 12.5
    beat(client, token)                                                 # within a minute: no second sample
    assert len(db.execute(select(MachineMetric)).scalars().all()) == 1


def test_activation_lock_is_reported_and_mailed(client, db):
    m, token = provisioned_machine(client, db)
    beat(client, token, hw=HW.replace('Disabled', 'Enabled'), gpu_cores=GPU, disk_bytes='251000193024')
    db.expire_all()
    assert db.get(Machine, m.id).activation_lock is True
    tasks.maintenance()
    db.expire_all()
    assert db.execute(select(OutMail).where(OutMail.subject.like('%激活锁%'))).scalar_one()
    tasks.maintenance()
    assert len(db.execute(select(OutMail).where(OutMail.subject.like('%激活锁%'))).scalars().all()) == 1    # once


# ---------- the rental life cycle ----------

def test_expiry_locks_and_renewal_unlocks(client, db):
    m, token = provisioned_machine(client, db)
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/dev/pay/' + no)
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    assert o.status == 'delivered' and o.machine_id == m.id
    dev = client.get('/api/devices').json()['devices'][0]
    assert dev['access']['uu_password'] == 'UUCODE2345' and dev['access']['ssh_user'] == 'mac'
    # the rental ends: the agent is told to lock
    d = db.execute(select(Device)).scalar_one()
    d.ends_at = now() - timedelta(minutes=1)
    db.commit()
    fulfill.expire(db)
    db.commit()
    jid, kind, args = job_in(beat(client, token))
    assert kind == 'lock' and args['tenant'] == 'mac'
    report(client, token, jid, access='locked', uu_code='RANDOM9999', msg='已锁定远程')
    db.expire_all()
    m = db.get(Machine, m.id)
    assert m.access == 'locked' and unseal(m.uu_password) == 'UUCODE2345'      # the lock's random code is not stored
    # renewal: unlock with new codes
    r = client.post('/api/devices/%d/renew' % d.id, json={'months': 1}).json()
    client.post('/api/dev/pay/' + r['no'])
    jid, kind, _ = job_in(beat(client, token))
    assert kind == 'unlock'
    report(client, token, jid, uu_id='123456789', uu_code='NEWCODE777', access='open')
    db.expire_all()
    assert db.get(Machine, m.id).access == 'open'
    assert client.get('/api/devices').json()['devices'][0]['access']['uu_password'] == 'NEWCODE777'
    renewal = db.execute(select(Order).where(Order.no == r['no'])).scalar_one()
    assert renewal.machine_id == m.id


def test_offline_or_locked_machines_are_not_delivered(client, db):
    m, token = provisioned_machine(client, db)
    m.agent_seen_at = now() - timedelta(minutes=30)
    db.commit()
    signup(client, db)
    assert client.post('/api/quote', json=dict(M4)).json()['in_stock'] is False
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/dev/pay/' + no)
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().status == 'preorder'
    # back online: the waiting pre-order gets it at the next maintenance run
    beat(client, token)
    tasks.maintenance()
    db.expire_all()
    assert db.execute(select(Order).where(Order.no == no)).scalar_one().status == 'delivered'
    # a locked machine is not handed out either
    m2 = add_machine(db, label='HAND-01')
    m2.agent_token, m2.agent_seen_at, m2.access = 'x' * 64, now(), 'locked'
    db.commit()
    assert client.post('/api/quote', json=dict(M4)).json()['in_stock'] is False


def test_rented_machine_going_offline_is_mailed_once(client, db):
    m, token = provisioned_machine(client, db)
    signup(client, db)
    client.post('/api/dev/pay/' + client.post('/api/orders', json=dict(M4, months=1)).json()['no'])
    db.expire_all()
    m = db.get(Machine, m.id)
    m.agent_seen_at = now() - timedelta(minutes=20)
    db.commit()
    tasks.maintenance()
    tasks.maintenance()
    db.expire_all()
    mails = db.execute(select(OutMail).where(OutMail.subject.like('%离线%'))).scalars().all()
    assert len(mails) == 1 and 'buyer@example.com' in mails[0].body
    beat(client, token)
    db.expire_all()
    assert db.execute(select(OutMail).where(OutMail.subject.like('%恢复在线%'))).scalar_one()


def test_unfinished_jobs_time_out(client, db):
    m, token = provisioned_machine(client, db)
    j = fleet.enqueue(db, m, 'reboot')
    db.commit()
    assert job_in(beat(client, token))[1] == 'reboot'
    j.sent_at = now() - timedelta(minutes=30)
    db.commit()
    assert tasks.maintenance()['timeouts'] == 1
    db.expire_all()
    assert db.get(MachineJob, j.id).status == 'failed'
    assert report(client, token, j.id).status_code == 409             # too late


def test_lock_and_unlock_replace_each_other(client, db):
    m, _ = provisioned_machine(client, db)
    fleet.lock(db, m, 'expired')
    fleet.unlock(db, m, 'renewed')
    db.commit()
    jobs = db.execute(select(MachineJob).where(MachineJob.kind.in_(('lock', 'unlock'))).order_by(MachineJob.id)).scalars().all()
    assert [(j.kind, j.status) for j in jobs] == [('lock', 'cancelled'), ('unlock', 'queued')]


# ---------- revenue ----------

def test_revenue_per_machine_month_and_mrr(client, db):
    m, token = provisioned_machine(client, db)
    signup(client, db)
    no = client.post('/api/orders', json=dict(M4, months=3, ai={'claude': {'tier': 1}})).json()['no']
    client.post('/api/dev/pay/' + no)
    db.expire_all()
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    per = revenue.per_machine(db)[m.id]
    share = o.total * (o.rent - o.discount) // o.total                           # in US cents: every payment method counts
    assert per == {'orders': 1, 'total': o.total, 'rent': share} and share < o.total
    months = revenue.monthly(db, 12)
    assert len(months) == 12 and months[-1]['total'] == o.total
    assert revenue.totals(db)['month']['total'] == o.total
    mrr, per_dev = revenue.mrr(db)
    assert mrr['total'] == o.total // 3 and mrr['devices'] == 1
    # a partial refund counts the rest
    o.refund_amount = 1000
    db.commit()
    assert revenue.per_machine(db)[m.id]['total'] == o.total - 1000
    # a refund takes it out again
    o.status = 'refunded'
    db.commit()
    assert revenue.per_machine(db).get(m.id) is None


# ---------- back office ----------

def test_fleet_pages_and_actions(client, db):
    m, token = provisioned_machine(client, db)
    beat(client, token)
    signup(client, db)
    client.post('/api/dev/pay/' + client.post('/api/orders', json=dict(M4, months=1)).json()['no'])
    client.post('/api/auth/logout')
    m2 = add_machine(db, label='HAND-02')
    admin_login(client, db)
    for path in ['/admin/fleet', '/admin/fleet?f=offline', '/admin/fleet?f=alert&sort=revenue', '/admin/fleet?q=buyer',
                 '/admin/fleet/settings', '/admin/machines/%d' % m.id, '/admin/machines/%d?range=7d' % m.id,
                 '/admin/machines/%d' % m2.id, '/admin/machines', '/admin/']:
        r = client.get(path)
        assert r.status_code == 200, (path, r.text[:800])
    page = client.get('/admin/fleet').text
    assert 'Mac-mini-A01' in page and 'buyer@example.com' in page and '<svg' in page
    assert '<svg' in client.get('/admin/machines/%d' % m.id).text
    # batch: the machine without an agent is skipped
    t = csrf(client, '/admin/fleet')
    r = client.post('/admin/fleet/batch', data={'csrf': t, 'action': 'probe', 'id': [str(m.id), str(m2.id)], 'back': '/admin/fleet'})
    assert '已为 1 台机器排队「诊断」，1 台没有安装代理已跳过' in r.text
    jid, kind, _ = job_in(beat(client, token))
    assert kind == 'probe'
    report(client, token, jid, probe='== 代理 ==\nUU 远程：/Applications/UU远程.app')
    assert 'UU远程.app' in client.get('/admin/machines/%d' % m.id).text
    # one machine
    t = csrf(client, '/admin/machines/%d' % m.id)
    client.post('/admin/machines/%d/job' % m.id, data={'csrf': t, 'kind': 'reboot'})
    assert job_in(beat(client, token))[1] == 'reboot'
    # cost and payback
    client.post('/admin/machines/%d' % m.id, data={'csrf': t, 'label': m.label, 'spec': m.spec_key, 'cost': '4,599.00',
                                                   'purchased_at': '2026-10-01', 'serial': 'C02TEST0001'})
    db.expire_all()
    assert db.get(Machine, m.id).cost_cny == 459900
    assert '回本' in client.get('/admin/fleet').text
    # unbinding locks the agent out
    client.post('/admin/machines/%d/agent' % m.id, data={'csrf': t, 'action': 'unbind'})
    assert beat(client, token).status_code == 401


def test_fleet_settings(client, db, tmp_path, monkeypatch):
    monkeypatch.setattr(fleet.settings, 'agent_packages_dir', str(tmp_path))
    admin_login(client, db)
    t = csrf(client, '/admin/fleet/settings')
    client.post('/admin/fleet/settings', data={'csrf': t, 'action': 'new_key'})
    db.expire_all()
    key = fleet.enroll_key(db)
    assert key.startswith('mk_') and key in client.get('/admin/fleet/settings').text
    from app.models import Setting
    assert db.get(Setting, 'agent_enroll_key').value != key                # stored encrypted
    base = {'csrf': t, 'agent_tenant_user': 'renter', 'agent_interval': '30', 'agent_offline_minutes': '5', 'agent_auto_list': 'on'}
    r = client.post('/admin/fleet/settings', data=dict(base, agent_tenant_user='root'))
    assert '系统保留名' in r.text
    r = client.post('/admin/fleet/settings', data=dict(base, agent_pkg_uu='missing.dmg'))
    assert '找不到这个文件' in r.text
    (tmp_path / 'UU.dmg').write_bytes(b'x')
    r = client.post('/admin/fleet/settings', data=dict(base, agent_pkg_uu='UU.dmg', agent_uu_app='/Applications/UU远程.app'))
    assert '代理设置已保存' in r.text
    db.expire_all()
    assert store.get(db, 'agent_tenant_user') == 'renter' and store.get(db, 'agent_tenant_admin') == '0'
    assert store.get(db, 'agent_auto_update') == '0' and store.get(db, 'agent_uu_app') == '/Applications/UU远程.app'
    assert db.execute(select(AuditLog).where(AuditLog.action == 'fleet_settings')).scalar_one()


def test_agent_endpoints_need_the_token(client, db):
    for path in ('/api/agent/heartbeat', '/api/agent/result'):
        assert client.post(path, data={}, headers={'Authorization': 'Bearer nope'}).status_code == 401
        assert client.post(path, data={}).status_code == 401


# ---------- hardening ----------

def test_enrolment_key_expires(client, db):
    enrol_key(db)
    store.put(db, 'agent_enroll_key_until', (now() - timedelta(minutes=1)).isoformat())
    db.commit()
    assert register(client).status_code == 403
    assert fleet.install_command(db) == ''


def test_an_enrolled_mac_cannot_be_taken_over(client, db):
    m, token = provisioned_machine(client, db)
    assert m.status == 'available'
    r = register(client)                                               # same serial, e.g. with a leaked key
    assert r.status_code == 409 and 'already_registered' in r.text
    assert beat(client, token).status_code == 200                      # the real agent keeps working
    m.agent_token = None                                               # 解除代理绑定
    db.commit()
    assert register(client).status_code == 200


def test_a_used_mac_is_listed_again_only_after_an_erase(client, db):
    m, token = provisioned_machine(client, db)
    fulfill.release_machine(m, db=db)
    db.commit()
    released = m.released_at
    # re-installed without erasing: macOS set-up is older than the end of the rental
    r = register(client, setup_done=str(int((released - timedelta(days=30)).timestamp())))
    t2 = token_of(r)
    jid, _, _ = job_in(beat(client, t2))
    report(client, t2, jid, uu_id='1', uu_code='X', access='open')
    db.expire_all()
    m = db.execute(select(Machine)).scalar_one()
    assert m.status == 'maintenance' and m.dirty
    # erased and set up again: listed by itself
    m.status = 'recycle'
    db.commit()
    r = register(client, setup_done=str(int((now() + timedelta(seconds=5)).timestamp())))
    t3 = token_of(r)
    jid, _, _ = job_in(beat(client, t3))
    report(client, t3, jid, uu_id='1', uu_code='X', access='open')
    db.expire_all()
    m = db.execute(select(Machine)).scalar_one()
    assert m.status == 'available' and not m.dirty


def test_outside_installers_need_a_checksum(monkeypatch):
    monkeypatch.setattr(fleet.settings, 'dev_mode', False)
    assert fleet.resolve_package('https://example.com/a.dmg')[2]
    assert fleet.resolve_package('http://example.com/a.dmg ' + 'ab' * 32)[2]
    url, sha, problem = fleet.resolve_package('https://example.com/a.dmg sha256=' + 'AB' * 32)
    assert problem is None and sha == 'ab' * 32 and url == 'https://example.com/a.dmg'
