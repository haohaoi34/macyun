"""Small in-process rate limiter (one app process behind Caddy). Keys are strings such as 'login:ip:1.2.3.4'."""
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException

_hits = defaultdict(deque)
_lock = threading.Lock()


def hit(key, limit, seconds):
    """Record one attempt; raise 429 when more than `limit` happened within `seconds`."""
    t = time.monotonic()
    with _lock:
        q = _hits[key]
        while q and q[0] <= t - seconds:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, 'too_many')
        q.append(t)
        if len(_hits) > 50000:              # forget idle keys
            for k in [k for k, v in _hits.items() if not v or v[-1] <= t - 3600][:10000]:
                _hits.pop(k, None)


def reset(key):
    with _lock:
        _hits.pop(key, None)
