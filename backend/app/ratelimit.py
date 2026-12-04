"""Shared sliding-window limits in production, with a bounded memory implementation for local development."""
import hashlib
import hmac
import ipaddress
import logging
import math
import threading
import time
from collections import deque

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .config import settings
from .db import engine

_hits = {}
_lock = threading.Lock()
_MAX_DEV_KEYS = 50_000
log = logging.getLogger(__name__)

_RECORD = text('''
INSERT INTO rate_limit_buckets (key_hash, hits, expires_at)
VALUES (:key, ARRAY[statement_timestamp()], statement_timestamp() + make_interval(secs => :seconds))
ON CONFLICT (key_hash) DO UPDATE
SET hits = ARRAY(SELECT x FROM unnest(rate_limit_buckets.hits) AS x
                 WHERE x > statement_timestamp() - make_interval(secs => :seconds)) || EXCLUDED.hits,
    expires_at = greatest(rate_limit_buckets.expires_at, EXCLUDED.expires_at)
WHERE (SELECT count(*) FROM unnest(rate_limit_buckets.hits) AS x
       WHERE x > statement_timestamp() - make_interval(secs => :seconds)) < :limit
RETURNING 1
''')
_COUNT = text('''
SELECT count(*) FROM rate_limit_buckets, unnest(hits) AS x
WHERE key_hash = :key AND x > statement_timestamp() - make_interval(secs => :seconds)
''')
_RETRY_AFTER = text('''
SELECT ceil(extract(epoch FROM min(x) + make_interval(secs => :seconds) - statement_timestamp()))
FROM rate_limit_buckets, unnest(hits) AS x
WHERE key_hash = :key AND x > statement_timestamp() - make_interval(secs => :seconds)
''')
_RESET = text('DELETE FROM rate_limit_buckets WHERE key_hash = :key RETURNING 1')
_PURGE = text('''
DELETE FROM rate_limit_buckets WHERE key_hash IN (
    SELECT key_hash FROM rate_limit_buckets WHERE expires_at <= statement_timestamp()
    ORDER BY expires_at LIMIT 10000 FOR UPDATE SKIP LOCKED
)
''')


def _digest(key):
    return hmac.new(settings.secret_key.encode(), key.encode(), hashlib.sha256).digest()


def _run(query, key, **params):
    with engine.begin() as db:
        db.execute(text("SET LOCAL lock_timeout = '750ms'"))
        db.execute(text("SET LOCAL statement_timeout = '1500ms'"))
        return db.execute(query, {'key': _digest(key), **params}).scalar()


def _unavailable():
    return HTTPException(503, 'server_error', headers={'Retry-After': '2'})


def _limited(retry_after):
    return HTTPException(429, 'too_many', headers={'Retry-After': str(max(1, math.ceil(retry_after or 0)))})


def hit(key, limit, seconds):
    """Record one attempt; raise 429 when more than `limit` happened within `seconds`."""
    if not settings.dev_mode:
        try:
            accepted = _run(_RECORD, key, limit=limit, seconds=seconds)
            if accepted is None:
                raise _limited(_run(_RETRY_AFTER, key, seconds=seconds))
        except SQLAlchemyError:
            raise _unavailable() from None
        return
    t = time.monotonic()
    with _lock:
        if key not in _hits and len(_hits) >= _MAX_DEV_KEYS:
            for idle in [k for k, (q, ttl) in _hits.items() if not q or q[-1] <= t - ttl]:
                del _hits[idle]
            if len(_hits) >= _MAX_DEV_KEYS:
                raise _unavailable()
        q, _ = _hits.setdefault(key, (deque(), seconds))
        while q and q[0] <= t - seconds:
            q.popleft()
        if len(q) >= limit:
            raise _limited(q[0] + seconds - t)
        q.append(t)


def reset(key):
    if not settings.dev_mode:
        try:
            _run(_RESET, key)
        except SQLAlchemyError:
            # A successful login can leave its existing limit in place if cleanup is unavailable.
            log.warning('rate limit reset deferred until expiry')
        return
    with _lock:
        _hits.pop(key, None)


def count(key, seconds):
    """Attempts recorded under key within the last `seconds`, without recording one."""
    if not settings.dev_mode:
        try:
            return _run(_COUNT, key, seconds=seconds)
        except SQLAlchemyError:
            raise _unavailable() from None
    t = time.monotonic()
    with _lock:
        q, _ = _hits.get(key, ((), seconds))
        return sum(1 for x in q if x > t - seconds)


def purge(db):
    if not settings.dev_mode:
        db.execute(_PURGE)


def ip_key(ip):
    """The address to count under: IPv4 as it is, IPv6 as its /64 network."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return ip or '?'
    if a.version == 6:
        if a.ipv4_mapped:
            return str(a.ipv4_mapped)
        return str(ipaddress.ip_network('%s/64' % a, strict=False))
    return str(a)
