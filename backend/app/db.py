from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

_args = {}
if settings.database_url.startswith('postgresql'):
    # A query or a lock wait never hangs a request for long: Postgres cancels it and the request fails cleanly.
    _args = {'connect_args': {'options': '-c statement_timeout=15000 -c lock_timeout=10000 -c idle_in_transaction_session_timeout=60000'},
             'pool_size': 10, 'max_overflow': 20, 'pool_timeout': 10}
engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True, future=True, **_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: one session per request, committed by the handler."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
