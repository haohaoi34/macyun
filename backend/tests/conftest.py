"""Tests run against a real PostgreSQL database (minibay_test), migrated with Alembic from scratch."""
import os
import subprocess
import sys

os.environ.update(DEV_MODE='1', RUN_TASKS='0', SITE_URL='http://testserver', ADMIN_EMAIL='ops@minibay.test',
                  DATABASE_URL=os.environ.get('TEST_DATABASE_URL', 'postgresql+psycopg://minibay@/minibay_test?host=/tmp/pg&port=5433'))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import engine, SessionLocal  # noqa: E402


@pytest.fixture(scope='session', autouse=True)
def schema():
    with engine.begin() as c:
        c.execute(text('DROP SCHEMA public CASCADE; CREATE SCHEMA public'))
    subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], cwd=ROOT, check=True, env=os.environ.copy(),
                   capture_output=True)
    yield


@pytest.fixture(autouse=True)
def clean():
    yield
    with engine.begin() as c:
        c.execute(text('ALTER TABLE audit_log DISABLE TRIGGER USER'))      # append-only in production
        c.execute(text('TRUNCATE users, sessions, email_codes, settings, machines, discount_codes, orders, devices, '
                       'hosting_requests, audit_log, out_mail, tickets, ticket_messages, topups, balance_txns, api_keys, api_applications, tg_recipients, tg_messages, '
                       'machine_jobs, machine_metrics, machine_metrics_hourly, compensations, invoices, webhooks, webhook_deliveries, mail_suppression, card_products, card_skus, card_batches, card_codes, card_orders RESTART IDENTITY CASCADE'))
        c.execute(text('ALTER TABLE audit_log ENABLE TRIGGER USER'))
    from app import ratelimit
    ratelimit._hits.clear()


@pytest.fixture(autouse=True)
def epay_gateway(monkeypatch):
    """A stand-in for the EPay merchant API (api.php?act=order): by default it reports every order as paid in full.
    Tests that need another answer set epay_gateway['answer'] to a dict, or to None for "unreachable"."""
    from app import epay
    from app.db import SessionLocal
    from app.models import Order, TopUp
    state = {}

    def fake_query(gateway, pid, key, no):
        if 'answer' in state:
            return state['answer']
        s = SessionLocal()
        try:
            cls = TopUp if no.startswith('TU') else Order
            x = s.query(cls).filter(cls.no == no).one_or_none()
            if x is None:
                return None
            fen = x.amount_cny if cls is TopUp else x.total_cny
            return {'code': 1, 'status': 1, 'out_trade_no': no, 'money': '%d.%02d' % divmod(fen, 100)}
        finally:
            s.close()
    monkeypatch.setattr(epay, 'query', fake_query)
    yield state


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        c.headers.update({'X-MB': '1'})
        yield c
