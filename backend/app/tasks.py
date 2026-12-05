"""Background worker: sends queued email at once, and every minute cancels stale unpaid orders, gives newly free
machines to pre-orders, expires rentals (which locks the Macs' remote access), warns the admin about pre-orders close
to their deadline, and checks the fleet (offline Macs, Activation Lock, jobs the agent never finished)."""
import logging
import threading
import time

from datetime import timedelta

from sqlalchemy import delete, text

from . import billing, cards, fleet, fulfill, health, mailer, monitor, notify, stock, webhooks
from .config import settings
from .db import SessionLocal
from .models import EmailCode, OutMail, Session, now

log = logging.getLogger('macyun.tasks')
_stop = threading.Event()
_hourly = {'last': 0.0}


def hourly():
    """Reconcile every balance with its ledger, check that backups keep coming, and warn about running out of stock."""
    db = SessionLocal()
    try:
        out = {'unbalanced': len(health.reconcile(db)), 'backup_problem': health.check_backups(db), 'stock_alerts': stock.alert_low(db),
               'metric_hours': fleet.rollup(db)}
        db.commit()
        return out
    except Exception:
        db.rollback()
        log.exception('hourly checks failed')
        return {}
    finally:
        db.close()


def maintenance():
    db = SessionLocal()
    try:
        if db.bind.dialect.name == 'postgresql' and not db.execute(text('SELECT pg_try_advisory_xact_lock(724001)')).scalar():
            return {}                                 # another process is doing it
        out = {'pay_reminded': fulfill.remind_unpaid(db), 'cancelled': fulfill.cancel_stale(db), 'served': fulfill.serve_preorders(db),
               'renewed': fulfill.auto_renew(db), 'wipe_warned': fulfill.warn_wipe(db),
               'expired': fulfill.expire(db), 'reminded': fulfill.remind_expiring(db), 'warned': fulfill.warn_deadlines(db),
               'topups_cancelled': billing.cancel_stale_topups(db, settings.unpaid_minutes), 'overdue': billing.warn_overdue(db),
               'cards_cancelled': cards.cancel_stale(db), 'cards_late': cards.warn_late(db)}
        out.update(fleet.maintenance(db))          # machine jobs that timed out, offline / Activation Lock alerts
        cleanup(db)
        db.commit()
        monitor.worker_ran()
        monitor.ping(db)                           # the dead man's switch: only after a round that worked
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
    webhooks.cleanup(db)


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


def send_telegram():
    db = SessionLocal()
    try:
        n = notify.deliver(db)
        db.commit()
        return n
    except Exception:
        db.rollback()
        log.exception('telegram delivery failed')
        return 0
    finally:
        db.close()


def send_webhooks():
    db = SessionLocal()
    try:
        n = webhooks.deliver(db)
        db.commit()
        return n
    except Exception:
        db.rollback()
        log.exception('webhook delivery failed')
        return 0
    finally:
        db.close()


def _run():
    last = 0.0
    while not _stop.is_set():
        if time.monotonic() - last >= 60:
            maintenance()
            last = time.monotonic()
        if time.monotonic() - _hourly['last'] >= 3600:
            hourly()
            _hourly['last'] = time.monotonic()
        while send_mail():
            pass
        send_telegram()
        send_webhooks()
        mailer.wait(5)


def start():
    monitor.start()
    t = threading.Thread(target=_run, name='macyun-tasks', daemon=True)
    t.start()
    return t


def stop():
    _stop.set()
    monitor.stop()
    mailer.kick()
