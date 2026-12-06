"""Watching the server from outside, and keeping its logs outside.

1. Health: GET /api/health answers 200 only while the database answers and the background worker ran in the last
   5 minutes; an uptime service (UptimeRobot, Better Stack, Cloudflare Health Checks ...) polls it and alerts you.
2. Dead man's switch: with heartbeat_url set (运营设置), the worker calls that address every 5 minutes after a good
   round (Healthchecks.io, Better Stack heartbeats, Uptime Kuma push ...). When the server, the database or the worker
   stops, the pings stop, and that service alerts you, even though this server can no longer send anything.
3. Log shipping: with log_ship_url set, application log lines (warnings and up, plus security events) and every new
   operation-log entry are sent in batches as a JSON array over HTTPS with "Authorization: Bearer <token>" (Better
   Stack Logs, Axiom, a Vector/Fluent Bit HTTP source ...). Someone who takes over this server cannot erase what has
   already left it."""
import collections
import logging
import socket
import threading
import time
from datetime import datetime, timezone

from sqlalchemy import select, text

from . import net, store
from .config import settings
from .db import SessionLocal
from .models import AuditLog, User

log = logging.getLogger('macyun.monitor')
HOST = socket.gethostname()
_state = {'worker_at': 0.0, 'ping_at': 0.0}
PING_SECONDS = 300


# ---------- health ----------

def worker_ran():
    _state['worker_at'] = time.monotonic()


def worker_problem():
    if not settings.run_tasks:
        return None
    worker_at = _state['worker_at']
    if not worker_at:
        return 'background worker has not completed its first round'
    if time.monotonic() - worker_at > 300:
        return 'background worker has not run for 5 minutes'
    return None


def healthy():
    """(ok, problem) for /api/health. No details leave the server: the problem is only logged."""
    try:
        db = SessionLocal()
        try:
            db.execute(text('SELECT 1'))
        finally:
            db.close()
    except Exception as e:
        return False, 'database: %s' % type(e).__name__
    problem = worker_problem()
    return problem is None, problem


def ping(db):
    """Called by the worker after a good round: the dead man's switch."""
    url = store.get(db, 'heartbeat_url')
    if not url or (_state['ping_at'] and time.monotonic() - _state['ping_at'] < PING_SECONDS):
        return False
    try:
        net.fetch('GET', url, timeout=8, require_success=True)
        _state['ping_at'] = time.monotonic()
        return True
    except net.NetError as e:
        log.warning('heartbeat ping failed: %s', e)
        return False


# ---------- log shipping ----------

class _Buffer(logging.Handler):
    """Keeps the last log records for the shipper (warnings and up, and everything from macyun.security)."""
    def __init__(self):
        super().__init__(level=logging.INFO)
        self.q = collections.deque(maxlen=5000)

    def emit(self, record):
        if record.name.startswith('macyun.monitor') or record.name.startswith('urllib3'):
            return                                  # never ship our own shipping errors (no loops)
        if record.levelno < logging.WARNING and not record.name.startswith('macyun.security'):
            return
        try:
            msg = record.getMessage()
            if record.exc_info:
                msg += '\n' + logging.Formatter().formatException(record.exc_info)
        except Exception:
            msg = str(record.msg)
        self.q.append({'dt': datetime.fromtimestamp(record.created, timezone.utc).isoformat(), 'level': record.levelname,
                       'logger': record.name, 'message': msg[:8000], 'service': 'macyun', 'host': HOST})


_buffer = _Buffer()
_stop = threading.Event()
_ship_lock = threading.Lock()
_conf = {'at': 0.0, 'url': '', 'token': '', 'on': False, 'audit_id': None}


def install():
    if _buffer not in logging.getLogger().handlers:
        logging.getLogger().addHandler(_buffer)


def _config():
    if time.monotonic() - _conf['at'] < 60:
        return _conf
    _conf['at'] = time.monotonic()
    db = SessionLocal()
    try:
        _conf['on'] = store.get(db, 'log_ship_on') == '1'
        _conf['url'] = store.get(db, 'log_ship_url')
        _conf['token'] = store.get(db, 'log_ship_token')
        if _conf['audit_id'] is None:
            try:
                _conf['audit_id'] = int(store.get(db, 'log_ship_audit_id') or 0)
            except ValueError:
                _conf['audit_id'] = 0
    finally:
        db.close()
    return _conf


def _audit_batch(limit=500):
    """New operation-log entries since the last shipped one."""
    db = SessionLocal()
    try:
        rows = db.execute(select(AuditLog.id, AuditLog.created_at, AuditLog.action, AuditLog.target, AuditLog.detail, User.email)
                          .outerjoin(User, User.id == AuditLog.actor_id).where(AuditLog.id > _conf['audit_id'])
                          .order_by(AuditLog.id).limit(limit)).all()
        return [{'dt': r.created_at.isoformat(), 'level': 'INFO', 'logger': 'audit', 'service': 'macyun', 'host': HOST,
                 'audit_id': r.id, 'action': r.action, 'target': r.target, 'actor': r.email or 'system',
                 'message': ('%s %s %s' % (r.action, r.target or '', r.detail or '')).strip()[:8000]} for r in rows]
    finally:
        db.close()


def _save_audit_id(n):
    db = SessionLocal()
    try:
        store.put(db, 'log_ship_audit_id', str(n))
        db.commit()
    finally:
        db.close()


def ship_once():
    """Send what is waiting. Returns how many records went out (0 when off or on failure)."""
    if not _ship_lock.acquire(blocking=False):
        return 0
    try:
        return _ship_batch()
    finally:
        _ship_lock.release()


def _ship_batch():
    c = _config()
    if not (c['on'] and c['url']):
        _buffer.q.clear()
        return 0
    audit = _audit_batch()
    batch = [_buffer.q.popleft() for _ in range(min(500, len(_buffer.q)))]
    records = batch + audit
    if not records:
        return 0
    headers = {'Authorization': 'Bearer ' + c['token']} if c['token'] else {}
    try:
        net.fetch('POST', c['url'], json_body=records, timeout=10, headers=headers, require_success=True)
    except net.NetError as e:
        for r in reversed(batch):                  # keep them for the next try
            _buffer.q.appendleft(r)
        log.warning('log shipping failed: %s', e)
        return 0
    if audit:
        _save_audit_id(audit[-1]['audit_id'])
        _conf['audit_id'] = audit[-1]['audit_id']
    return len(records)


def _loop():
    while not _stop.wait(5):
        try:
            ship_once()
        except Exception:
            log.exception('log shipper failed')


def start():
    install()
    threading.Thread(target=_loop, name='macyun-logship', daemon=True).start()


def stop():
    _stop.set()


def status(db):
    """For the back office."""
    return {'heartbeat': bool(store.get(db, 'heartbeat_url')), 'ship_on': store.get(db, 'log_ship_on') == '1',
            'ship_url': store.get(db, 'log_ship_url'), 'queued': len(_buffer.q), 'audit_id': _conf['audit_id']}

