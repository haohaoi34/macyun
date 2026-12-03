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
        c.execute(text('TRUNCATE users, sessions, email_codes, settings, machines, discount_codes, orders, devices, '
                       'hosting_requests, audit_log, out_mail, tickets, ticket_messages RESTART IDENTITY CASCADE'))
    from app import ratelimit
    ratelimit._hits.clear()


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
