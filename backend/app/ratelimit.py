"""Small in-process rate limiter (one app process behind Caddy). Keys are strings such as 'login:ip:1.2.3.4'.
IPv6 addresses are counted per /64 network (ip_key), because one customer line usually gets a whole /64 and could
otherwise switch to a fresh address for every attempt."""
import ipaddress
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


def count(key, seconds):
    """Attempts recorded under key within the last `seconds`, without recording one."""
    t = time.monotonic()
    with _lock:
        return sum(1 for x in _hits.get(key, ()) if x > t - seconds)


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
