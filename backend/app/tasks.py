"""Background worker: sends queued email at once, and every minute cancels stale unpaid orders, gives newly free
machines to pre-orders, expires rentals and warns the admin about pre-orders close to their deadline."""
import logging
import threading
import time

from datetime import timedelta

from sqlalchemy import delete, text

from . import fulfill, mailer
from .db import SessionLocal
from .models import EmailCode, OutMail, Session, now

log = logging.getLogger('macyun.tasks')
_stop = threading.Event()


def maintenance():
    db = SessionLocal()
    try:
        if db.bind.dialect.name == 'postgresql' and not db.execute(text('SELECT pg_try_advisory_xact_lock(724001)')).scalar():
            return {}                                 # another process is doing it
        out = {'cancelled': fulfill.cancel_stale(db), 'served': fulfill.serve_preorders(db),
               'expired': fulfill.expire(db), 'warned': fulfill.warn_deadlines(db)}
        cleanup(db)
        db.commit()
        if any(out.values()):
            log.info('maintenance %s', out)
        return out
    except Exception:
        db.rollback()
        log.exception('maintenance failed')
        return {}
    finally:
        db.close()


def cleanup(db):
    """Drop what is no longer needed: expired sign-ins, old verification codes, mail older than 180 days."""
    t = now()
    db.execute(delete(Session).where(Session.expires_at < t))
    db.execute(delete(EmailCode).where(EmailCode.created_at < t - timedelta(days=1)))
    db.execute(delete(OutMail).where(OutMail.status != 'queued', OutMail.created_at < t - timedelta(days=180)))


def send_mail():
    db = SessionLocal()
    try:
        n = mailer.deliver(db)
        db.commit()
        return n
    except Exception:
        db.rollback()
        log.exception('mail delivery failed')
        return 0
    finally:
        db.close()


def _run():
    last = 0.0
    while not _stop.is_set():
        if time.monotonic() - last >= 60:
            maintenance()
            last = time.monotonic()
        while send_mail():
            pass
        mailer.wait(15)


def start():
    t = threading.Thread(target=_run, name='macyun-tasks', daemon=True)
    t.start()
    return t


def stop():
    _stop.set()
    mailer.kick()
