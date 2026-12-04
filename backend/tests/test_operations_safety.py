import io
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app import monitor, net, ratelimit, store
from app.config import Settings
from app.models import AuditLog


@pytest.mark.parametrize('status', [401, 429, 503])
def test_log_shipping_retries_unacknowledged_batch(db, monkeypatch, status):
    db.add(AuditLog(action='operations_test'))
    store.put(db, 'log_ship_on', '1')
    store.put(db, 'log_ship_url', 'https://logs.example.test')
    db.commit()
    monkeypatch.setattr(monitor, '_conf', dict(monitor._conf, at=0.0, audit_id=None))

    def rejected(request, timeout):
        raise HTTPError(request.full_url, status, 'rejected', {}, io.BytesIO(b'{}'))

    monkeypatch.setattr(net._opener, 'open', rejected)
    assert monitor.ship_once() == 0
    assert monitor._conf['audit_id'] == 0
    assert not store.get(db, 'log_ship_audit_id')

    class Accepted(io.BytesIO):
        status = 204

    monkeypatch.setattr(net._opener, 'open', lambda *args, **kwargs: Accepted())
    assert monitor.ship_once() >= 1
    db.expire_all()
    assert int(store.get(db, 'log_ship_audit_id')) > 0


def test_development_cannot_enable_simulated_payments_on_public_host(monkeypatch):
    monkeypatch.setenv('SITE_URL', 'http://macyun.top')
    with pytest.raises(RuntimeError, match='development mode is only for local machines'):
        Settings()


def test_production_rate_limit_shares_budget_between_connections(db, monkeypatch):
    monkeypatch.setattr(ratelimit.settings, 'dev_mode', False)

    def request(_):
        try:
            ratelimit.hit('ops-test', 4, 60)
        except HTTPException as exc:
            return exc.status_code
        return 200

    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(request, range(12)))
    assert responses.count(200) == 4
    assert responses.count(429) == 8
    assert ratelimit.count('ops-test', 60) == 4
    db.execute(text('UPDATE rate_limit_buckets SET expires_at = CURRENT_TIMESTAMP'))
    ratelimit.purge(db)
    db.commit()
    assert ratelimit.count('ops-test', 60) == 0
