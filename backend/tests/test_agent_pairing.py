import secrets
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app import agent_pairing, fleet, store
from app.models import AgentPairing, Machine, MachineJob, now
from test_fleet import GPU, HW, beat, enrol_key, job_in, provisioned_machine, register, report, token_of

CODE = '73A9F011'


def new_token():
    return 'mp_' + secrets.token_urlsafe(32)


def pair(client, token, **extra):
    fields = dict(code=CODE, serial='C02TEST0001', hw=HW, gpu_cores=GPU, disk_bytes='251000193024',
                  mem_bytes=str(16 << 30), hostname='Mac-mini-A01', os='26.5', v='1.0')
    fields.update(extra)
    return client.post('/api/agent/pair', data=fields, headers={'Authorization': 'Bearer ' + token, 'X-MB': ''})


def test_pairing_creates_inventory_only_after_approval(client, db):
    pair_token = new_token()
    initial = pair(client, pair_token)
    assert initial.status_code == 202 and initial.text == 'pending\n'
    assert initial.headers['Cache-Control'] == 'no-store'
    assert int(initial.headers['Retry-After']) == 30
    assert pair(client, pair_token).status_code == 202
    assert db.scalar(select(func.count()).select_from(Machine)) == 0
    assert db.scalar(select(func.count()).select_from(MachineJob)) == 0
    row, = agent_pairing.pending(db)
    assert row.serial == 'C02TEST0001' and row.token_hash == fleet.digest(pair_token)
    assert row.code == CODE and row.sealed_token is None
    with pytest.raises(agent_pairing.PairingError, match='bad_code'):
        agent_pairing.approve(db, row.id, 'FFFFFFFF')
    db.rollback()
    assert pair(client, pair_token, serial='C02TEST9999').status_code == 409
    m = agent_pairing.approve(db, row.id, row.code)
    db.commit()
    reply = pair(client, pair_token)
    assert reply.status_code == 200 and pair(client, pair_token).text == reply.text
    assert reply.headers['Cache-Control'] == 'no-store'
    token = token_of(reply)
    db.expire_all()
    assert row.sealed_token and token not in row.sealed_token
    assert row.metadata_fields == {}
    other = pair(client, new_token())
    assert other.status_code == 202 and token not in other.text
    assert beat(client, pair_token).status_code == 401
    jid, task, _ = job_in(beat(client, token))
    assert task == 'setup'
    report(client, token, jid, access='open')
    db.expire_all()
    assert m.status == 'maintenance'
    assert row.status == 'complete' and row.sealed_token is None
    assert pair(client, pair_token).status_code == 410


def test_pair_reject_and_expire(client, db):
    first, second = new_token(), new_token()
    for token in (first, second):
        assert pair(client, token).status_code == 202
    expiry, rejected = agent_pairing.pending(db)
    agent_pairing.reject(db, rejected.id, rejected.code)
    expiry.expires_at = now() - timedelta(seconds=1)
    db.commit()
    assert agent_pairing.pending(db) == []
    assert pair(client, first).text == 'error rejected\n'
    assert pair(client, second).text == 'error expired\n'
    agent_pairing.cleanup(db, now())
    db.commit()
    db.refresh(expiry)
    assert expiry.status == 'expired' and expiry.metadata_fields == {}


def test_cannot_replace_existing_bound_mac(client, db):
    m, current_token = provisioned_machine(client, db)
    pair_token = new_token()
    assert pair(client, pair_token, serial=m.serial.lower()).status_code == 202
    row, = agent_pairing.pending(db)
    with pytest.raises(agent_pairing.PairingError, match='already_registered'):
        agent_pairing.approve(db, row.id, row.code)
    db.rollback()
    assert beat(client, current_token).status_code == 200
    assert pair(client, pair_token).status_code == 202
    db.refresh(m)
    assert m.agent_token == fleet.digest(current_token)


def test_pair_capacity_and_validation_keep_the_original_request(client, db, monkeypatch):
    assert pair(client, 'wrong').status_code == 401
    assert pair(client, new_token(), serial='C02OTHER0002').status_code == 400
    assert pair(client, new_token(), mem_bytes='1e12').status_code == 400
    assert pair(client, new_token(), hw='a' * 32769).status_code == 413
    monkeypatch.setattr(agent_pairing, 'MAX_PENDING', 1)
    token = new_token()
    assert pair(client, token).status_code == 202
    excess = pair(client, new_token())
    assert excess.status_code == 503 and excess.headers.get('Retry-After') == '60'
    assert pair(client, token).status_code == 202
    assert len(agent_pairing.pending(db)) == 1


def test_production_setup_installs_only_approved_remote_tool_artifacts(client, db, monkeypatch):
    pair_token = new_token()
    assert pair(client, pair_token).status_code == 202
    requested, = agent_pairing.pending(db)
    agent_pairing.approve(db, requested.id, requested.code)
    db.commit()
    paired = token_of(pair(client, pair_token))

    enrol_key(db)
    managed = token_of(register(client, serial='C02TEST0002'))
    uu_url = 'https://downloads.example.test/UURemote.pkg'
    store.put(db, 'agent_pkg_uu', uu_url + ' ' + '1a' * 32)
    store.put(db, 'agent_pkg_sunlogin', 'https://bad.example.test/Remote.command ' + '2b' * 32)
    store.put(db, 'agent_pkg_extra', 'https://downloads.example.test/Other.dmg ' + '3c' * 32)
    store.put(db, 'agent_uu_app', '/tmp/agent.app')
    db.commit()

    monkeypatch.setattr(fleet.settings, 'dev_mode', False)
    _, kind, args = job_in(beat(client, paired))
    assert (kind, args['paired_install'], args['pkg']) == ('setup', '1', 'uu|' + uu_url + '|' + '1a' * 32)
    assert args['uu_app'] == '' and args['tenant_admin'] == '0'
    _, kind, args = job_in(beat(client, managed))
    assert kind == 'setup' and 'pkg' not in args and 'paired_install' not in args
