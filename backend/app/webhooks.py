"""Webhooks for resellers: a customer with approved API access registers HTTPS addresses of their own server and we
POST each event there as JSON, signed with the endpoint's secret.

  Macyun-Event: device.ready            Macyun-Delivery: <event id, the same on every retry>
  Macyun-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256(secret, "<t>.<raw body>")>

A 2xx answer within 10 seconds counts as delivered; anything else is retried after 1 min, 5 min, 30 min, 2 h, 6 h,
12 h and 24 h, then given up. An endpoint that fails 50 deliveries in a row is switched off (the customer sees why in
the account page and can switch it on again). Payloads never contain passwords or remote-access codes: the reseller
reads those with a trade key from GET /api/v1/devices/{id}.

Safety: only https:// on a public address (no private, loopback or link-local ranges, checked again for every
delivery and pinned for the connection, so a DNS answer cannot be switched to an internal address in between), no
redirects followed, at most 64 KB of the answer read."""
import hashlib
import hmac
import http.client
import ipaddress
import json
import logging
import re
import secrets
import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta
from urllib.parse import quote, urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from .config import settings
from .models import AuditLog, User, Webhook, WebhookDelivery, now
from .security import seal, unseal

log = logging.getLogger('macyun.webhooks')

EVENTS = {
    'order.paid': '订单付款成功（新购或续费）',
    'device.ready': '机器已开通，可以连接',
    'device.renewed': '续费到账，到期时间已延长',
    'device.expiring': '即将到期（到期前 7、3、1 天）',
    'device.expired': '已到期，远程已关闭',
    'device.released': '保留期结束，机器已收回',
    'device.reset': '客户环境已重置，连接密码已更换',
    'order.refunded': '订单退款',
    'shop_order.delivered': 'Claude 代开 / 成品号订单已发货（兑换内容用交易密钥读取）',
}
RETRY = (60, 300, 1800, 7200, 21600, 43200, 86400)
DISABLE_AFTER = 50
MAX_PER_USER = 5
MAX_REPLAYS = 3
TIMEOUT = 10
DELIVERY_LEASE = timedelta(minutes=5)


class WebhookError(ValueError):
    pass


# ---------- addresses ----------

def _public(ip):
    a = ipaddress.ip_address(ip)
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    return a.is_global and not (a.is_private or a.is_loopback or a.is_link_local or a.is_multicast or a.is_reserved or a.is_unspecified)


def _address(url):
    if len(url) > 500 or any(ord(char) < 33 or ord(char) == 127 for char in url):
        raise WebhookError('webhook_bad_url')
    try:
        url.encode('utf-8')
        u = urlsplit(url)
        port = u.port
    except ValueError as exc:
        raise WebhookError('webhook_bad_url') from exc
    dev = settings.dev_mode
    if u.scheme != 'https' and not (dev and u.scheme == 'http'):
        raise WebhookError('webhook_https_only')
    if not u.hostname or u.username is not None or u.password is not None or '\\' in url or port == 0:
        raise WebhookError('webhook_bad_url')
    return u, port or (443 if u.scheme == 'https' else 80)


def check_url(url):
    """The normalised URL, or WebhookError(code). Resolves the host: every address it has must be public."""
    url = (url or '').strip()
    u, port = _address(url)
    resolve(u.hostname, port)
    return url


def resolve(host, port):
    """A public address to connect to, or WebhookError."""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError, OSError):
        raise WebhookError('webhook_unresolvable')
    ips = sorted({i[4][0] for i in infos})
    if not ips:
        raise WebhookError('webhook_unresolvable')
    if not settings.dev_mode and not all(_public(ip) for ip in ips):
        raise WebhookError('webhook_private_address')
    return ips[0]


class _Pinned(http.client.HTTPSConnection):
    """HTTPS to one already checked address, with the certificate checked for the host name."""
    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self):
        sock = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


class _PinnedPlain(http.client.HTTPConnection):     # development only
    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout)
        self._ip = ip

    def connect(self):
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


def sign(secret, body: bytes, t=None):
    t = int(t if t is not None else time.time())
    mac = hmac.new(secret.encode(), b'%d.' % t + body, hashlib.sha256).hexdigest()
    return 't=%d,v1=%s' % (t, mac)


def post(url, secret, body: bytes, event, event_id):
    """POST one delivery. Returns (http status or None, error text or None)."""
    try:
        u, port = _address(url)
        ip = resolve(u.hostname, port)
    except (WebhookError, ValueError) as e:
        return None, str(e)
    cls = _Pinned if u.scheme == 'https' else _PinnedPlain
    conn = cls(u.hostname, port, ip, TIMEOUT)
    path = quote(u.path or '/', safe="/:@!$&'()*+,;=%")
    if u.query:
        path += '?' + quote(u.query, safe="/?:@!$&'()*+,;=%")
    headers = {'Content-Type': 'application/json', 'User-Agent': 'macyun-webhooks/1', 'Macyun-Event': event,
               'Macyun-Delivery': event_id, 'Macyun-Signature': sign(secret, body)}
    try:
        conn.request('POST', path, body=body, headers=headers)
        r = conn.getresponse()
        return r.status, None if 200 <= r.status < 300 else 'HTTP %d' % r.status
    except (OSError, http.client.HTTPException, ssl.SSLError) as e:
        return None, type(e).__name__ + (': ' + str(e)[:120] if str(e) else '')
    finally:
        conn.close()


# ---------- endpoints ----------

def new_secret():
    return 'whsec_' + secrets.token_urlsafe(24)


def create(db: DB, user: User, url, events):
    if user.api_access != 'approved':
        raise WebhookError('api_not_approved')
    if any(event not in EVENTS for event in events or []):
        raise WebhookError('webhook_bad_event')
    events = sorted(set(events or []))
    url = check_url(url)
    from . import billing
    user = billing.lock(db, user.id)
    if user.api_access != 'approved':
        raise WebhookError('api_not_approved')
    n = db.execute(select(Webhook.id).where(Webhook.user_id == user.id)).all()
    if len(n) >= MAX_PER_USER:
        raise WebhookError('webhook_limit')
    secret = new_secret()
    w = Webhook(user_id=user.id, url=url, secret=seal(secret), events=events, enabled=True)
    db.add(w)
    db.flush()
    db.add(AuditLog(actor_id=user.id, action='webhook_create', target='webhook:%d' % w.id, detail=url[:200]))
    return w, secret


def json_of(w: Webhook):
    return {'id': w.id, 'url': w.url, 'events': w.events or [], 'all_events': not w.events, 'enabled': w.enabled,
            'disabled_reason': w.disabled_reason, 'failures_in_a_row': w.fails,
            'last_success_at': w.last_ok_at.isoformat() if w.last_ok_at else None, 'last_error': w.last_error,
            'created_at': w.created_at.isoformat() if w.created_at else None}


def enable_after_failures(w: Webhook):
    """Allow owner recovery only for automatic suspensions. The caller holds the endpoint row lock."""
    if w.enabled:
        return True
    if not re.fullmatch(r'failed [0-9]+ deliveries in a row', w.disabled_reason or ''):
        return False
    w.enabled, w.disabled_reason, w.fails = True, None, 0
    return True


def deliveries_of(db: DB, w: Webhook, limit=20):
    rows = db.execute(select(WebhookDelivery).where(WebhookDelivery.webhook_id == w.id).order_by(WebhookDelivery.id.desc()).limit(limit)).scalars()
    return [delivery_json(x) for x in rows]


def delivery_json(x):
    return {'id': x.event_id, 'event': x.event, 'status': x.status, 'attempts': x.attempts, 'response_code': x.response_code,
            'error': x.error, 'created_at': x.created_at.isoformat(), 'sent_at': x.sent_at.isoformat() if x.sent_at else None,
            'replays': x.replays}


def replay(db: DB, user_id, hook_id, event_id, actor_id=None):
    """Queue a failed delivery for its original receiver and preserve the signed payload."""
    hook = db.execute(select(Webhook).where(Webhook.id == hook_id, Webhook.user_id == user_id)
                      .with_for_update().execution_options(populate_existing=True)).scalar_one_or_none()
    if hook is None:
        raise WebhookError('not_found')
    delivery = db.execute(select(WebhookDelivery).filter_by(webhook_id=hook_id, event_id=event_id)
                          .with_for_update().execution_options(populate_existing=True)).scalar_one_or_none()
    if delivery is None:
        raise WebhookError('not_found')
    if not hook.enabled or hook.user.status != 'active' or hook.user.api_access != 'approved':
        raise WebhookError('webhook_disabled')
    if delivery.status != 'failed':
        raise WebhookError('webhook_delivery_not_failed')
    if delivery.replays >= MAX_REPLAYS:
        raise WebhookError('webhook_replay_limit')
    delivery.replays += 1
    delivery.status, delivery.attempts, delivery.next_at = 'queued', 0, now()
    delivery.lease_id = delivery.error = delivery.response_code = None
    db.add(AuditLog(actor_id=actor_id or user_id, action='webhook_replay',
                    target='webhook:%d' % hook_id, detail=delivery.event_id))
    return delivery_json(delivery)


# ---------- events ----------

def order_data(o):
    from .api.v1 import order_json
    j = order_json(o)
    if o.refund_amount:
        j['refunded'] = o.refund_amount
    return {'order': j}


def shop_order_data(o):
    from .api.v1 import shop_order_json
    return {'shop_order': shop_order_json(o)}                        # never the codes: read them with a trade key


def device_data(d):
    from .api.v1 import device_json
    return {'device': dict(device_json(d, False), connection=None)}      # never passwords: read them with a trade key


def emit(db: DB, user_id, event, data):
    """Queue `event` for every enabled endpoint of this customer that wants it (inside the caller's transaction, so a
    rolled-back change never notifies). Returns how many deliveries were queued."""
    hooks = db.execute(select(Webhook).join(User, User.id == Webhook.user_id).where(
        Webhook.user_id == user_id, Webhook.enabled.is_(True), User.api_access == 'approved')).scalars().all()
    n = 0
    business_id = 'evt_' + secrets.token_hex(12)
    created_at = now().isoformat()
    for w in hooks:
        if w.events and event not in w.events:
            continue
        eid = 'evt_' + secrets.token_hex(12)
        payload = json.dumps({'id': eid, 'event_id': business_id, 'type': event, 'created_at': created_at, 'data': data}, ensure_ascii=False,
                             separators=(',', ':'))
        db.add(WebhookDelivery(webhook_id=w.id, event_id=eid, event=event, payload=payload, status='queued', attempts=0, next_at=now()))
        n += 1
    return n


def test(db: DB, w: Webhook):
    """A 'ping' event, sent at the next delivery round (within a few seconds)."""
    eid = 'evt_' + secrets.token_hex(12)
    payload = json.dumps({'id': eid, 'event_id': eid, 'type': 'ping', 'created_at': now().isoformat(),
                          'data': {'webhook_id': w.id}}, separators=(',', ':'))
    db.add(WebhookDelivery(webhook_id=w.id, event_id=eid, event='ping', payload=payload, status='queued', attempts=0, next_at=now()))
    return eid


def deliver(db: DB, limit=20):
    """Lease due rows, send outside the database transaction, and persist each result."""
    q = (select(WebhookDelivery).where(WebhookDelivery.status == 'queued', WebhookDelivery.next_at <= now())
         .order_by(WebhookDelivery.next_at, WebhookDelivery.id).limit(limit).execution_options(populate_existing=True))
    if db.bind.dialect.name == 'postgresql':
        q = q.with_for_update(skip_locked=True)
    rows = db.execute(q).scalars().all()
    work = []
    missing_secrets = []
    for x in rows:
        w = x.webhook
        if not w.enabled or w.user.status != 'active' or w.user.api_access != 'approved':
            x.status, x.error = 'failed', 'endpoint disabled'
            x.lease_id = None
            continue
        if x.attempts > len(RETRY):
            x.status, x.error, x.lease_id = 'failed', 'delivery result unavailable', None
            continue
        x.lease_id = secrets.token_hex(16)
        x.next_at = now() + DELIVERY_LEASE
        x.attempts += 1
        secret = unseal(w.secret)
        if secret:
            work.append((x.id, w.id, x.lease_id, (w.url, secret, x.payload.encode(), x.event, x.event_id)))
        else:
            missing_secrets.append((x.id, w.id, x.lease_id))
    db.commit()
    for row_id, hook_id, lease_id in missing_secrets:
        _finish(db, row_id, hook_id, lease_id, None, 'signing secret unavailable')
    if work:
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = {pool.submit(post, *job[3]): job[:3] for job in work}
            for future in as_completed(jobs):
                row_id, hook_id, lease_id = jobs[future]
                try:
                    code, error = future.result()
                except Exception:
                    log.error('webhook transport failed for delivery %s', row_id)
                    code, error = None, 'transport unavailable'
                _finish(db, row_id, hook_id, lease_id, code, error)
    return len(rows)


def _finish(db, row_id, hook_id, lease_id, code, err):
    w = db.get(Webhook, hook_id, with_for_update=True, populate_existing=True)
    x = db.get(WebhookDelivery, row_id, with_for_update=True, populate_existing=True)
    if w and x and x.lease_id == lease_id:
        x.lease_id = None
        x.response_code = code
        x.error = (err or '')[:300] or None
        if err is None:
            x.status, x.sent_at = 'sent', now()
            w.fails, w.last_ok_at, w.last_error = 0, now(), None
        else:
            w.fails += 1
            w.last_error = ('%s · %s' % (x.event, err))[:300]
            if x.attempts > len(RETRY):
                x.status = 'failed'
            else:
                x.next_at = now() + timedelta(seconds=RETRY[x.attempts - 1])
            if w.fails >= DISABLE_AFTER and w.enabled:
                w.enabled = False
                w.disabled_reason = 'failed %d deliveries in a row' % w.fails
                db.add(AuditLog(action='webhook_disabled', target='webhook:%d' % w.id, detail=w.last_error))
    db.commit()


def cleanup(db: DB):
    from sqlalchemy import delete
    db.execute(delete(WebhookDelivery).where(WebhookDelivery.status != 'queued', WebhookDelivery.created_at < now() - timedelta(days=30)))
