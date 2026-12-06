"""The public API, v1: for customers' own programs, with an API key instead of a browser sign-in.

Authentication: 'Authorization: Bearer mcy_live_…'. A key works only while its owner's API access is approved and
the account is active, and only from the key's allowed addresses when it has any. 'read' keys can look; 'trade' keys
can also order and renew machines (paid from the account balance and credit line) and see connection details.

Conventions: JSON in and out; money in integer US cents; times in ISO 8601 with offset; lists newest first with
'limit' and 'starting_after'; errors as {"error": code, "message": text} with the HTTP status of the problem (and
"fields" naming each wrong field). Unknown fields are refused, so a misspelt field never silently orders something
else. Ordering and renewing need an 'Idempotency-Key' header: repeating a request with the same key returns the order
the first attempt created instead of ordering again. "dry_run": true checks an order or renewal completely (price,
stock, funds, account state) without charging anything.

The full guide for people and for AI assistants: GET /api/v1/llms.txt; the machine-readable spec: GET /api/v1/openapi.json."""
import hashlib
import json
import re

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DB

import ipaddress

from .. import billing, cards, guest, mailer, payments, pricing, ratelimit
from ..config import settings
from ..db import get_db
from ..models import ApiKey, BalanceTxn, CardOrder, CardSku, Device, Order, User, now, spec_key
from ..security import client_ip, unseal
from .shop import SpecIn, create_order, priced, stock_counts
from .wallet import hash_key

router = APIRouter(prefix='/api/v1')

MESSAGES = {
    'missing_key': 'Send your API key in the Authorization header: "Bearer mcy_live_…".',
    'invalid_key': 'This API key does not exist or has been revoked.',
    'api_not_approved': 'API access for this account is not approved.',
    'api_suspended': 'API access for this account is suspended. Contact support.',
    'account_disabled': 'This account is disabled. Contact support.',
    'ip_not_allowed': 'This API key cannot be used from your IP address.',
    'insufficient_scope': 'This API key does not have the permission required by this operation.',
    'rate_limited': 'Too many requests. Wait a little and try again.',
    'bad_request': 'The request body or a parameter is missing or invalid.',
    'bad_idempotency_key': 'Idempotency-Key must be 1 to 64 characters: letters, digits, "-", "_", ".", ":".',
    'idempotency_conflict': 'This Idempotency-Key was already used for a different request.',
    'price_changed': 'The current USD total exceeds max_total. Quote again and obtain approval before retrying.',
    'missing_max_total': 'Send max_total in integer USD cents for a real purchase or renewal.',
    'bad_sku': 'Unknown sku. Get valid values from GET /api/v1/catalog.',
    'bad_model': 'Unknown model.', 'bad_chip': 'This chip is not available for this model.',
    'bad_variant': 'This CPU/GPU combination is not available for this chip.', 'bad_memory': 'This memory size is not available.',
    'bad_storage': 'This storage size is not available.', 'bad_term': 'months must be 1, 3, 6 or 12.', 'bad_ai': 'Unknown AI subscription tier.',
    'out_of_stock': 'No machine with this configuration is free right now. Nothing was charged. Retry later, or set allow_preorder to true.',
    'insufficient_funds': 'Balance plus credit line is less than the order total. Nothing was charged. Add funds and try again.',
    'account_overdue': 'The account balance is past due. New orders and renewals are paused until it is repaid.',
    'cannot_renew': 'This device cannot be renewed (it is pending, released or has no machine).',
    'not_found': 'Not found. Check the path and the id or order number.',
    'method_not_allowed': 'This path does not accept this HTTP method. See GET /api/v1/openapi.json.',
    'missing_idempotency_key': 'Send an Idempotency-Key header (a new UUID for each new order or renewal; the same one when retrying).',
    'bad_reference': 'reference must be 1 to 64 characters: letters, digits, "-", "_", ".", ":", "/", "#".',
    'server_error': 'Something went wrong on our side. Retry purchases with the original request and Idempotency-Key.',
    'too_many_unpaid': 'Too many unpaid orders on this account.',
    'discount_invalid': 'Unknown or inactive discount code.', 'discount_expired': 'This discount code has expired.',
    'discount_used_up': 'This discount code has been used up.', 'discount_already_used': 'You have already used this discount code.',
    'discount_min_months': 'This discount code needs a longer term.', 'discount_wrong_model': 'This discount code is for another model.',
    'discount_new_only': 'This discount code is for new orders only.', 'discount_not_started': 'This discount code is not active yet.',
    'inactive': 'This device is not running (it is pending, expired or released).',
    'no_agent': 'This Mac is managed by hand: restart and reset are not available. Open a support ticket instead.',
    'agent_old': 'The management agent on this Mac is being updated. Try again in a few minutes.',
    'locked': 'Remote access to this Mac is closed (the rental expired). Renew it first.',
    'machine_offline': 'The Mac is not reachable right now, so it cannot take the command. We are notified automatically and are on it.',
    'job_running': 'A restart, reset or set-up is already in progress on this Mac. Wait until it finishes.',
    'confirm_required': 'Resetting deletes every file on the Mac. Send {"confirm": "erase"} to go ahead.',
    'webhook_https_only': 'Webhook URLs must start with https://.',
    'webhook_bad_url': 'This is not a usable webhook URL.',
    'webhook_private_address': 'Webhook URLs must point to a public address (not a private, loopback or link-local one).',
    'webhook_unresolvable': 'The webhook host name does not resolve.',
    'webhook_limit': 'An account can have at most 5 webhook endpoints. Delete one first.',
    'webhook_bad_event': 'Use event names from GET /webhooks. An empty list subscribes to all events.',
    'webhook_disabled': 'This endpoint is disabled. Contact support if an administrator disabled it.',
    'webhook_delivery_not_failed': 'Only failed deliveries can be replayed.',
    'webhook_replay_limit': 'This delivery has already reached its replay limit.',
    'not_for_sale': 'This shop option is not on sale. Get valid sku ids from GET /api/v1/shop/products.',
    'bad_quantity': 'qty must be between 1 and the option\'s max_qty (see GET /api/v1/shop/products).',
    'over_limit': 'This purchase would go over the product\'s daily limit for your account. Try a smaller qty, or tomorrow.',
    'not_delivered': 'This shop order has not been delivered yet, so there is nothing to show. Wait for shop_order.delivered.',
    'bad_pay_method': 'This product cannot be paid from the account balance, so it cannot be bought through the API.',
}
IDEM = re.compile(r'^[A-Za-z0-9_.:\-]{1,64}$')
REF = re.compile(r'^[A-Za-z0-9_.:/#\-]{1,64}$')
AI_KEYS = {'provider', 'tier', 'ban_protection'}


def message(code):
    return MESSAGES.get(code, 'Request failed.')


class ApiError(HTTPException):
    """An error that also names the fields that are wrong: {"error", "message", "fields": [{"field", "problem"}]}."""
    def __init__(self, status, code, fields=None, headers=None):
        super().__init__(status, code, headers=headers)
        self.fields = fields


def validation_fields(errors):
    """FastAPI's validation errors, as {"field": "body.months", "problem": "..."} a person or an AI can act on."""
    out = []
    for e in errors[:20]:
        loc = [str(x) for x in e.get('loc', ()) if x != 'body']
        field = '.'.join(loc) or 'body'
        t = e.get('type', '')
        if t == 'extra_forbidden':
            problem = 'unknown field: check the spelling against GET /api/v1/openapi.json'
        elif t == 'missing':
            problem = 'required'
        elif t == 'json_invalid':
            field, problem = 'body', 'not valid JSON'
        else:
            problem = str(e.get('msg', 'invalid'))[:200]
        out.append({'field': field, 'problem': problem})
    return out


# ---------- authentication ----------

def ip_ok(k: ApiKey, ip):
    if not k.allowed_ips:
        return True
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in ipaddress.ip_network(n, strict=False) for n in k.allowed_ips.split(',') if n)


def api_key(request: Request, db: DB = Depends(get_db)) -> ApiKey:
    """The API key of this request. Browser cookies are never looked at here, so a signed-in browser cannot be made
    to call this API (no CSRF)."""
    auth = request.headers.get('authorization') or ''
    scheme, _, token = auth.partition(' ')
    token = token.strip()
    if scheme.lower() != 'bearer' or not token:
        raise HTTPException(401, 'missing_key', headers={'WWW-Authenticate': 'Bearer'})
    ip = client_ip(request)
    ratelimit.hit('v1:ip:' + ratelimit.ip_key(ip), 600, 60)                      # guessing keys from one address
    k = db.execute(select(ApiKey).where(ApiKey.key_hash == hash_key(token))).scalar_one_or_none()
    if not k or k.revoked_at:
        raise HTTPException(401, 'invalid_key', headers={'WWW-Authenticate': 'Bearer'})
    u = k.user
    if u.status != 'active':
        raise HTTPException(403, 'account_disabled')
    if u.api_access == 'suspended':
        raise HTTPException(403, 'api_suspended')
    if u.api_access != 'approved':
        raise HTTPException(403, 'api_not_approved')
    if not ip_ok(k, ip):
        raise HTTPException(403, 'ip_not_allowed')
    ratelimit.hit('v1:key:%d' % k.id, 120, 60)
    t = now()
    if not k.last_used_at or (t - k.last_used_at).total_seconds() > 60 or k.last_used_ip != ip:
        k.last_used_at, k.last_used_ip = t, ip
        db.commit()
    request.state.api_key = k
    return k


def scoped_key(scope):
    def require_scope(k: ApiKey = Depends(api_key)) -> ApiKey:
        if k.scope not in (scope, 'trade'):
            raise HTTPException(403, 'insufficient_scope')
        ratelimit.hit('v1:trade:%d' % k.user_id, 30, 60)
        return k
    return require_scope


order_key = scoped_key('order')
device_key = scoped_key('device')
hook_key = scoped_key('hooks')
secret_key = scoped_key('secret')


def can_read_secrets(key):
    return key.scope in ('secret', 'trade')


# ---------- serialisation ----------

def iso(dt):
    return dt.isoformat() if dt else None


def _slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def sku(model, chip, cpu, gpu, memory_gb, storage_gb):
    return '%s_%s_%dc%dg_%dgb_%dgb' % (_slug(model), _slug(chip), cpu, gpu, memory_gb, storage_gb)


def spec_json(x):
    return {'sku': sku(x.model, x.chip, x.cpu, x.gpu, x.memory_gb, x.storage_gb), 'model': x.model, 'chip': x.chip, 'cpu_cores': x.cpu,
            'gpu_cores': x.gpu, 'memory_gb': x.memory_gb, 'storage_gb': x.storage_gb}


def ai_json(items):
    return [{'provider': a.get('provider'), 'tier': a.get('tier'), 'name': ('%s %s' % (a.get('brand') or '', a.get('name') or '')).strip(),
             'ban_protection': bool(a.get('guard')), **({'status': a['status']} if 'status' in a else {})} for a in items or []]


def order_json(o: Order):
    return {'no': o.no, 'reference': o.reference, 'type': o.kind, 'status': o.status, 'spec': spec_json(o), 'months': o.months, 'ai': ai_json(o.ai),
            'amounts': {'currency': 'USD', 'machine_monthly': o.machine_monthly, 'rent': o.rent, 'ai_monthly': o.ai_monthly,
                        'discount': o.discount, 'ai_discount': o.ai_discount or 0, 'total': o.total},
            'discount_code': o.discount_code, 'pay_method': o.pay_method, 'device_id': o.device_id, 'created_at': iso(o.created_at),
            'paid_at': iso(o.paid_at), 'delivered_at': iso(o.delivered_at), 'preorder_deadline': iso(o.deadline_at) if o.status == 'preorder' else None}


def device_json(d: Device, secrets_ok):
    status = d.effective_status
    j = {'id': d.id, 'status': status, 'spec': spec_json(d), 'ai': ai_json(d.ai), 'order_no': d.order.no if d.order else None,
         'starts_at': iso(d.starts_at), 'ends_at': iso(d.ends_at), 'connection': None}
    if status == 'active' and d.machine:
        m = d.machine
        c = {'ip': m.ip, 'ssh_user': m.ssh_user, 'uu_code': m.uu_code, 'sunlogin_id': m.sunlogin_id}
        if secrets_ok:
            c.update(ssh_password=unseal(m.ssh_password) or None, uu_password=unseal(m.uu_password) or None,
                     sunlogin_code=unseal(m.sunlogin_code) or None)
        j['connection'] = c
    return j


def account_json(db: DB, u: User):
    s = billing.state(db, u)
    return {'email': u.email, 'currency': 'USD', 'balance': s['balance'], 'credit_limit': s['credit_limit'], 'available': s['available'],
            'debt': {'amount': s['debt'], 'since': iso(s['debt_since']), 'due_at': iso(s['due_at']), 'overdue': s['overdue']}}


def txn_json(t: BalanceTxn):
    return {'id': t.id, 'type': t.kind, 'amount': t.amount, 'balance_after': t.balance_after, 'order_no': t.order.no if t.order else t.card_order.no if t.card_order else None,
            'note': t.note, 'created_at': iso(t.created_at)}


# ---------- endpoints ----------

@router.get('/account')
def account(k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    return account_json(db, k.user)


@router.get('/catalog')
def catalog(model: str = '', in_stock: bool = False, k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    stock = stock_counts(db)
    cat = pricing.catalog()
    items = []
    for s in pricing.all_specs():
        if model and s[0].lower() != model.lower():
            continue
        free = stock.get(spec_key(*s), 0)
        if in_stock and not free:
            continue
        items.append({'sku': sku(*s), 'model': s[0], 'chip': s[1], 'cpu_cores': s[2], 'gpu_cores': s[3], 'memory_gb': s[4], 'storage_gb': s[5],
                      'monthly': pricing.machine_monthly(*s), 'in_stock': free})
    terms = [{'months': t[0], 'rent_multiplier': t[1]} for t in cat['terms']]
    ai = [{'provider': p, 'tier': i + 1, 'name': '%s %s' % (t['brand'], t['name']), 'monthly': t['price'], 'ban_protection_monthly': t['guard']}
          for p, tiers in cat['ai'].items() for i, t in enumerate(tiers)]
    return {'currency': 'USD', 'terms': terms, 'ai': ai, 'machines': items, 'preorder_hours': settings.preorder_hours}


class SpecV1(BaseModel):
    model_config = ConfigDict(extra='forbid')     # a misspelt field is an error, never silently ignored
    sku: str = ''
    model: str = ''
    chip: str = ''
    cpu_cores: int = 0
    gpu_cores: int = 0
    memory_gb: int = 0
    storage_gb: int = 0
    months: int = 1
    ai: list[dict] = Field(default_factory=list)          # [{"provider": "claude", "tier": 1, "ban_protection": false}]
    discount_code: str = ''


def to_spec(b: SpecV1, previous_order=None):
    if b.sku:
        if previous_order is not None:
            o = previous_order
            hit = (o.model, o.chip, o.cpu, o.gpu, o.memory_gb, o.storage_gb)
            if sku(*hit) != b.sku.strip().lower():
                raise HTTPException(409, 'idempotency_conflict')
        else:
            hit = next((s for s in pricing.all_specs() if sku(*s) == b.sku.strip().lower()), None)
            if not hit:
                raise HTTPException(400, 'bad_sku')
        model, chip, cpu, gpu, mem, ssd = hit
    else:
        model, chip, cpu, gpu, mem, ssd = b.model, b.chip, b.cpu_cores, b.gpu_cores, b.memory_gb, b.storage_gb
    ai = {}
    for i, a in enumerate(b.ai or []):
        extra = sorted(set(a) - AI_KEYS) if isinstance(a, dict) else []
        if extra:
            raise ApiError(400, 'bad_request', fields=[{'field': 'ai[%d].%s' % (i, k), 'problem': 'unknown field: check the spelling '
                                                        '(allowed: provider, tier, ban_protection)'} for k in extra])
        if (not isinstance(a.get('provider'), str) or a['provider'] in ai
                or isinstance(a.get('tier'), bool) or not isinstance(a.get('tier'), int) or not isinstance(a.get('ban_protection', False), bool)):
            raise HTTPException(400, 'bad_ai')
        if previous_order is None and a['provider'] not in pricing.catalog()['ai']:
            raise HTTPException(400, 'bad_ai')
        ai[a['provider']] = {'tier': a['tier'], 'guard': a.get('ban_protection', False)}
    if len(b.discount_code) > 40:
        raise HTTPException(400, 'discount_invalid')
    return SpecIn(model=model, chip=chip, cpu=cpu, gpu=gpu, memory_gb=mem, storage_gb=ssd, months=b.months, ai=ai, code=b.discount_code)


def code_attempt(k: ApiKey, s):
    if s.code.strip():
        ratelimit.hit('v1:code:%d' % k.user_id, 30, 600)        # guessing discount codes


@router.post('/quote')
def quote(body: SpecV1, k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    s = to_spec(body)
    code_attempt(k, s)
    q, d, _ = priced(db, s, k.user, strict=bool(s.code))
    free = stock_counts(db).get(spec_key(s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb), 0)
    return {'spec': {'sku': sku(s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb), 'model': s.model, 'chip': s.chip,
                     'cpu_cores': s.cpu, 'gpu_cores': s.gpu, 'memory_gb': s.memory_gb, 'storage_gb': s.storage_gb},
            'months': s.months, 'in_stock': free,
            'amounts': {'currency': 'USD', 'machine_monthly': q['machine_monthly'], 'rent': q['rent'], 'ai_monthly': q['ai_monthly'],
                        'discount': q['discount'], 'ai_discount': q['ai_discount'], 'total': q['total']},
            'account': account_json(db, k.user)}


class OrderV1(SpecV1):
    allow_preorder: bool = False
    note: str = Field('', max_length=1000)
    reference: str | None = None                  # your own id for this order: your customer, your job
    dry_run: bool = False                         # check everything, charge nothing
    max_total: int | None = Field(None, ge=0, strict=True, description='Maximum approved charge in integer USD cents')


def clean_reference(value):
    if value is None or value == '':
        return None
    if not REF.fullmatch(value):
        raise HTTPException(400, 'bad_reference')
    return value


def request_hash(**parts):
    """A fingerprint of what was asked for, so the same Idempotency-Key with a different request is refused."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def spec_parts(s):
    return {'spec': [s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb], 'months': s.months,
            'ai': sorted([p, v.get('tier'), bool(v.get('guard'))] for p, v in (s.ai or {}).items()), 'code': (s.code or '').strip().upper()}


def dry_run_result(db: DB, k: ApiKey, s, kind, allow_preorder=True, device=None, max_total=None):
    """What placing this order or renewal would do, checked the same way, without changing anything. Errors are the
    same as for the real request (402 insufficient_funds, 409 out_of_stock, 402 account_overdue, 400 ...)."""
    u = k.user
    if billing.overdue(db, u):
        raise HTTPException(402, 'account_overdue')
    q, d, _ = priced(db, s, u, kind=kind, strict=True)
    free = stock_counts(db).get(spec_key(s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb), 0)
    if kind == 'new' and not free and not allow_preorder:
        raise HTTPException(409, 'out_of_stock')
    payments.check_amount(q['total'], 0, max_total)
    if u.balance + u.credit_limit < q['total']:
        raise HTTPException(402, 'insufficient_funds')
    return {'dry_run': True, 'type': kind, 'device_id': device.id if device else None,
            'spec': spec_json(SimpleSpec(s)), 'months': s.months, 'in_stock': free,
            'would_be': 'delivered' if kind == 'renew' or free else 'preorder',
            'amounts': {'currency': 'USD', 'machine_monthly': q['machine_monthly'], 'rent': q['rent'], 'ai_monthly': q['ai_monthly'],
                        'discount': q['discount'], 'ai_discount': q['ai_discount'], 'total': q['total']},
            'balance_after': u.balance - q['total'], 'account': account_json(db, u)}


class SimpleSpec:
    def __init__(self, s):
        self.model, self.chip, self.cpu, self.gpu, self.memory_gb, self.storage_gb = s.model, s.chip, s.cpu, s.gpu, s.memory_gb, s.storage_gb


def idem_key(value, required=True):
    if value is None or not value.strip():
        if required:
            raise HTTPException(400, 'missing_idempotency_key')
        return None
    value = value.strip()
    if not IDEM.fullmatch(value):
        raise HTTPException(400, 'bad_idempotency_key')
    return value


def replay(db: DB, user_id, key):
    old = db.scalar(select(Order).where(Order.user_id == user_id, Order.idempotency_key == key))
    if old is None and db.scalar(select(CardOrder.id).where(CardOrder.user_id == user_id, CardOrder.idempotency_key == key)):
        raise HTTPException(409, 'idempotency_conflict')
    return old


def placed(db: DB, o: Order, secrets_ok, response: Response, status):
    response.status_code = status
    return {'order': order_json(o), 'device': device_json(o.device, secrets_ok) if o.device else None, 'account': account_json(db, o.user)}


def purchase_fingerprint(max_total, **intent):
    if max_total is not None:          # preserve fingerprints of previously accepted requests
        intent['max_total'] = max_total
    return request_hash(**intent)


def replay_purchase(db, old, api_key, fingerprint, response, legacy=None):
    if old is None:
        return None
    if not old.idempotency_hash or old.idempotency_hash not in (fingerprint, legacy):
        raise HTTPException(409, 'idempotency_conflict')
    return placed(db, old, can_read_secrets(api_key), response, 200)


def require_max_total(max_total):
    if not settings.dev_mode and max_total is None:
        raise HTTPException(400, 'missing_max_total')


@router.post('/orders')
def place_order(body: OrderV1, response: Response, idempotency_key: str | None = Header(None), k: ApiKey = Depends(order_key),
                db: DB = Depends(get_db)):
    ref = clean_reference(body.reference)
    if body.dry_run:
        idem_key(idempotency_key, required=False)
        s = to_spec(body)
        code_attempt(k, s)
        return dry_run_result(db, k, s, 'new', allow_preorder=body.allow_preorder, max_total=body.max_total)
    key = idem_key(idempotency_key)
    account_id = k.user_id
    billing.lock(db, account_id)
    old = replay(db, account_id, key)
    s = to_spec(body, previous_order=old)
    h = purchase_fingerprint(body.max_total, kind='new', allow_preorder=body.allow_preorder, note=body.note,
                             reference=ref, **spec_parts(s))
    cached = replay_purchase(db, old, k, h, response)
    if cached is not None:
        return cached
    require_max_total(body.max_total)
    code_attempt(k, s)
    try:
        o, _ = create_order(db, k.user, s, 'new', 'balance', k.user.lang, note=body.note, api_key=k, idem=key,
                            allow_preorder=body.allow_preorder, max_total=body.max_total, reference=ref)
        o.idempotency_hash = h
        db.commit()
    except IntegrityError:
        db.rollback()
        cached = replay_purchase(db, replay(db, account_id, key), k, h, response)
        if cached is None:
            raise
        return cached
    mailer.kick()
    return placed(db, o, can_read_secrets(k), response, 201)


def page(q, limit):
    return max(1, min(100, limit))              # 1 to 100 items, default 20


@router.get('/orders')
def list_orders(limit: int = Query(20), starting_after: str = '', reference: str = '', status: str = '', k: ApiKey = Depends(api_key),
                db: DB = Depends(get_db)):
    q = select(Order).where(Order.user_id == k.user_id, guest.shown(Order))
    if reference:
        q = q.where(Order.reference == clean_reference(reference))
    if status:
        q = q.where(Order.status == status)
    if starting_after:
        ref = db.execute(select(Order.id).where(Order.user_id == k.user_id, Order.no == starting_after)).scalar_one_or_none()
        if ref is None:
            raise HTTPException(400, 'bad_request')
        q = q.where(Order.id < ref)
    n = page(q, limit)
    rows = db.execute(q.order_by(Order.id.desc()).limit(n + 1)).scalars().all()
    return {'data': [order_json(o) for o in rows[:n]], 'has_more': len(rows) > n}


@router.get('/orders/{no}')
def get_order(no: str, k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    o = db.execute(select(Order).where(Order.user_id == k.user_id, Order.no == no, guest.shown(Order))).scalar_one_or_none()
    if not o:
        raise HTTPException(404, 'not_found')
    return {'order': order_json(o), 'device': device_json(o.device, can_read_secrets(k)) if o.device else None}


@router.get('/devices')
def list_devices(status: str = '', k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    q = select(Device).where(Device.user_id == k.user_id, Device.status != 'released')
    if status:
        q = q.where(Device.effective_status == status)
    rows = db.execute(q.order_by(Device.id.desc())).scalars().all()
    return {'data': [device_json(d, can_read_secrets(k)) for d in rows]}


def my_device(db: DB, k: ApiKey, device_id):
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == k.user_id)).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    return d


@router.get('/devices/{device_id}')
def get_device(device_id: int, k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    return device_json(my_device(db, k, device_id), can_read_secrets(k))


class RenewV1(BaseModel):
    model_config = ConfigDict(extra='forbid')
    months: int = 1
    discount_code: str = ''
    reference: str | None = None
    dry_run: bool = False
    max_total: int | None = Field(None, ge=0, strict=True, description='Maximum approved charge in integer USD cents')


@router.post('/devices/{device_id}/renew')
def renew(device_id: int, body: RenewV1, response: Response, idempotency_key: str | None = Header(None), k: ApiKey = Depends(order_key),
          db: DB = Depends(get_db)):
    d = my_device(db, k, device_id)
    ref = clean_reference(body.reference)
    ai = {a['provider']: {'tier': a.get('tier'), 'guard': a.get('guard')} for a in d.ai or [] if a.get('tier')}
    s = SpecIn(model=d.model, chip=d.chip, cpu=d.cpu, gpu=d.gpu, memory_gb=d.memory_gb, storage_gb=d.storage_gb, months=body.months,
               ai=ai, code=body.discount_code)
    if body.dry_run:
        idem_key(idempotency_key, required=False)
        if d.status not in ('active', 'expired') or not d.machine_id:
            raise HTTPException(409, 'cannot_renew')
        code_attempt(k, s)
        return dry_run_result(db, k, s, 'renew', device=d, max_total=body.max_total)
    key = idem_key(idempotency_key)
    account_id = k.user_id
    billing.lock(db, account_id)
    h = purchase_fingerprint(body.max_total, kind='renew', device=d.id, reference=ref, months=body.months,
                             code=(body.discount_code or '').strip().upper())
    legacy = request_hash(kind='renew', device=d.id, reference=ref, **spec_parts(s)) if body.max_total is None else None
    cached = replay_purchase(db, replay(db, account_id, key), k, h, response, legacy=legacy)
    if cached is not None:
        return cached
    require_max_total(body.max_total)
    code_attempt(k, s)
    if d.status not in ('active', 'expired') or not d.machine_id:
        raise HTTPException(409, 'cannot_renew')
    try:
        o, _ = create_order(db, k.user, s, 'renew', 'balance', k.user.lang, device=d, api_key=k, idem=key,
                            max_total=body.max_total, reference=ref)
        o.idempotency_hash = h
        db.commit()
    except IntegrityError:
        db.rollback()
        cached = replay_purchase(db, replay(db, account_id, key), k, h, response)
        if cached is None:
            raise
        return cached
    mailer.kick()
    return placed(db, o, can_read_secrets(k), response, 201)


@router.post('/devices/{device_id}/reboot')
def reboot(device_id: int, k: ApiKey = Depends(device_key), db: DB = Depends(get_db)):
    """Restart the Mac (about 2 minutes). Rate-limited to 5 per hour per device."""
    from .account import start_job
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == k.user_id).with_for_update()).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    ratelimit.hit('reboot:device:%d' % d.id, 5, 3600)
    start_job(db, d, 'reboot', k.user_id)
    db.commit()
    return {'ok': True, 'device': device_json(d, can_read_secrets(k))}


class ResetV1(BaseModel):
    model_config = ConfigDict(extra='forbid')
    confirm: str = ''


@router.post('/devices/{device_id}/reset')
def reset(device_id: int, body: ResetV1, k: ApiKey = Depends(device_key), db: DB = Depends(get_db)):
    """Delete the user account on the Mac with every file in it and create a fresh one with new passwords (about 10
    minutes; the device.reset webhook says when). Rate-limited to 2 per day per device."""
    from .account import start_job
    if body.confirm != 'erase':
        raise HTTPException(400, 'confirm_required')
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == k.user_id).with_for_update()).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    ratelimit.hit('reset:device:%d' % d.id, 2, 86400)
    start_job(db, d, 'reset', k.user_id)
    db.commit()
    return {'ok': True, 'device': device_json(d, can_read_secrets(k))}


# ---------- webhooks ----------

class WebhookV1(BaseModel):
    model_config = ConfigDict(extra='forbid')
    url: str = Field(max_length=500)
    events: list[str] = Field(default_factory=list, max_length=20)


def _hook(db: DB, k: ApiKey, hid, lock=False):
    from ..models import Webhook
    q = select(Webhook).where(Webhook.id == hid, Webhook.user_id == k.user_id)
    w = db.scalar(q.with_for_update() if lock else q)
    if not w:
        raise HTTPException(404, 'not_found')
    return w


@router.get('/webhooks')
def list_webhooks(k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    from .. import webhooks
    from ..models import Webhook
    rows = db.execute(select(Webhook).where(Webhook.user_id == k.user_id).order_by(Webhook.id)).scalars().all()
    return {'data': [webhooks.json_of(w) for w in rows], 'events': list(webhooks.EVENTS)}


@router.post('/webhooks', status_code=201)
def create_webhook(body: WebhookV1, k: ApiKey = Depends(hook_key), db: DB = Depends(get_db)):
    """The answer includes the signing secret; it is never shown again."""
    from .. import webhooks
    ratelimit.hit('webhook:user:%d' % k.user_id, 20, 3600)
    try:
        w, secret = webhooks.create(db, k.user, body.url, body.events)
    except webhooks.WebhookError as e:
        raise HTTPException(400, str(e))
    db.commit()
    return dict(webhooks.json_of(w), secret=secret)


@router.delete('/webhooks/{hid}')
def delete_webhook(hid: int, k: ApiKey = Depends(hook_key), db: DB = Depends(get_db)):
    from ..models import AuditLog
    w = _hook(db, k, hid)
    db.add(AuditLog(actor_id=k.user_id, action='webhook_delete', target='webhook:%d' % w.id, detail=w.url[:200]))
    db.delete(w)
    db.commit()
    return {'ok': True}


@router.post('/webhooks/{hid}/test')
def test_webhook(hid: int, k: ApiKey = Depends(hook_key), db: DB = Depends(get_db)):
    from .. import webhooks
    ratelimit.hit('webhook-test:user:%d' % k.user_id, 10, 600)
    w = _hook(db, k, hid, lock=True)
    if not webhooks.enable_after_failures(w):
        raise HTTPException(409, 'webhook_disabled')
    eid = webhooks.test(db, w)
    db.commit()
    mailer.kick()
    return {'ok': True, 'event_id': eid}


@router.get('/webhooks/{hid}/deliveries')
def webhook_deliveries(hid: int, k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    from .. import webhooks
    return {'data': webhooks.deliveries_of(db, _hook(db, k, hid), 50)}


@router.post('/webhooks/{hid}/deliveries/{event_id}/replay')
def replay_webhook_delivery(hid: int, event_id: str, k: ApiKey = Depends(hook_key), db: DB = Depends(get_db)):
    from .. import webhooks
    ratelimit.hit('webhook-replay:user:%d' % k.user_id, 10, 600)
    try:
        result = webhooks.replay(db, k.user_id, hid, event_id)
    except webhooks.WebhookError as error:
        raise HTTPException(404 if str(error) == 'not_found' else 409, str(error)) from error
    db.commit()
    return result


@router.get('/transactions')
def transactions(limit: int = Query(20), starting_after: int = 0, k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    q = select(BalanceTxn).where(BalanceTxn.user_id == k.user_id)
    if starting_after:
        q = q.where(BalanceTxn.id < starting_after)
    n = page(q, limit)
    rows = db.execute(q.order_by(BalanceTxn.id.desc()).limit(n + 1)).scalars().all()
    return {'data': [txn_json(t) for t in rows[:n]], 'has_more': len(rows) > n}


# ---------- the shop: Claude activation and ready-made accounts ----------
# The same products and rules as the website's shop (app/cards.py): paid from the balance only (never the credit
# line), the product's daily limit, pre-orders only where the option allows them and only with allow_preorder.
# What a delivered order contains (codes, account details) is read with a trade key from POST /shop/orders/{no}/reveal,
# which counts as delivery, exactly like "Show codes" on the website.

SHOP_LANG = 'en'


def shop_sku_json(s: CardSku, c):
    n = cards.free(c)
    return {'id': s.id, 'label': cards.sku_label(s, SHOP_LANG), 'price': s.price, 'max_qty': max(1, s.max_qty),
            'state': cards.state(s, n), 'in_stock': n, 'preorder_hours': s.ship_hours if s.preorder else None}


def shop_product_json(p, c):
    from . import cards as shop_api
    j = shop_api.product_json(None, p, SHOP_LANG, c)
    return {'slug': p.slug, 'category': {'membership': 'activation', 'gift_card': 'account'}.get(p.category, 'other'),
            'brand': p.brand, 'name': j['name'], 'region': j['region'] or None,
            'skus': [shop_sku_json(s, c.get(s.id)) for s in p.skus if s.active]}


def shop_order_json(o: CardOrder):
    p = o.sku.product if o.sku else None
    return {'no': o.no, 'reference': o.reference, 'status': o.status, 'product': {'slug': p.slug if p else None, 'name': cards.order_name(o, SHOP_LANG)},
            'sku': {'id': o.sku_id, 'label': cards.order_label(o, SHOP_LANG)}, 'qty': o.qty, 'price': o.price, 'total': o.total, 'currency': 'USD',
            'pay_method': o.pay_method, 'created_at': iso(o.created_at), 'paid_at': iso(o.paid_at), 'delivered_at': iso(o.delivered_at),
            'preorder_deadline': iso(o.deadline_at) if o.status == 'preorder' else None, 'revealed': o.revealed_at is not None}


def shop_error(e):
    return HTTPException(e.status, 'server_error' if e.status >= 500 else e.code)


@router.get('/shop/products')
def shop_products(k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    from .cards import for_sale
    ps = for_sale(db)
    c = cards.counts(db, [s.id for p in ps for s in p.skus])
    return {'currency': 'USD', 'products': [shop_product_json(p, c) for p in ps]}


class ShopOrderV1(BaseModel):
    model_config = ConfigDict(extra='forbid')
    sku_id: int = Field(description='An option id from GET /shop/products')
    qty: int = Field(1, description='How many, 1 to the option\'s max_qty')
    allow_preorder: bool = False
    reference: str | None = None
    dry_run: bool = False
    max_total: int | None = Field(None, ge=0, strict=True, description='Maximum approved charge in integer USD cents')


def shop_replay(db: DB, k: ApiKey, key, fingerprint, response):
    old = db.execute(select(CardOrder).where(CardOrder.user_id == k.user_id, CardOrder.idempotency_key == key)).scalar_one_or_none() if key else None
    if old is None:
        if db.scalar(select(Order.id).where(Order.user_id == k.user_id, Order.idempotency_key == key)):
            raise HTTPException(409, 'idempotency_conflict')
        return None
    if old.idempotency_hash != fingerprint:
        raise HTTPException(409, 'idempotency_conflict')
    response.status_code = 200
    return {'shop_order': shop_order_json(old), 'account': account_json(db, old.user)}


@router.post('/shop/orders')
def shop_place(body: ShopOrderV1, response: Response, idempotency_key: str | None = Header(None), k: ApiKey = Depends(order_key),
               db: DB = Depends(get_db)):
    ref = clean_reference(body.reference)
    key = idem_key(idempotency_key, required=not body.dry_run)
    if not body.dry_run:
        billing.lock(db, k.user_id)
        h = request_hash(kind='shop', sku=body.sku_id, qty=body.qty, allow_preorder=body.allow_preorder, reference=ref, max_total=body.max_total)
        cached = shop_replay(db, k, key, h, response)
        if cached is not None:
            return cached
        require_max_total(body.max_total)
    s = db.get(CardSku, body.sku_id)
    if s is None:
        raise HTTPException(404, 'not_for_sale')
    try:
        u = k.user
        if body.dry_run:
            free, total = cards.check_purchase(db, u, s, body.qty, 'balance', allow_preorder=body.allow_preorder)
            payments.check_amount(total, 0, body.max_total)
            return {'dry_run': True, 'sku': {'id': s.id, 'label': cards.sku_label(s, SHOP_LANG)}, 'qty': body.qty, 'price': s.price, 'total': total,
                    'currency': 'USD', 'in_stock': free, 'would_be': 'delivered' if free >= body.qty else 'preorder',
                    'balance_after': u.balance - total, 'account': account_json(db, u)}
        o, _ = cards.place(db, u, s, body.qty, 'balance', u.lang, max_total=body.max_total,
                           allow_preorder=body.allow_preorder, reference=ref)
    except cards.CardError as e:
        db.rollback()
        raise shop_error(e)
    o.api_key_id, o.idempotency_key, o.idempotency_hash = k.id, key, h
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        cached = shop_replay(db, k, key, h, response)
        if cached is None:
            raise
        return cached
    mailer.kick()
    response.status_code = 201
    return {'shop_order': shop_order_json(o), 'account': account_json(db, o.user)}


@router.get('/shop/orders')
def shop_orders(limit: int = Query(20), starting_after: str = '', reference: str = '', status: str = '', k: ApiKey = Depends(api_key),
                db: DB = Depends(get_db)):
    q = select(CardOrder).where(CardOrder.user_id == k.user_id, guest.shown(CardOrder))
    if reference:
        q = q.where(CardOrder.reference == clean_reference(reference))
    if status:
        q = q.where(CardOrder.status == status)
    if starting_after:
        ref = db.execute(select(CardOrder.id).where(CardOrder.user_id == k.user_id, CardOrder.no == starting_after)).scalar_one_or_none()
        if ref is None:
            raise HTTPException(400, 'bad_request')
        q = q.where(CardOrder.id < ref)
    n = page(q, limit)
    rows = db.execute(q.order_by(CardOrder.id.desc()).limit(n + 1)).scalars().all()
    return {'data': [shop_order_json(o) for o in rows[:n]], 'has_more': len(rows) > n}


def my_shop_order(db: DB, k: ApiKey, no, lock=False):
    q = select(CardOrder).where(CardOrder.user_id == k.user_id, CardOrder.no == no[:32], guest.shown(CardOrder))
    o = db.execute(q.with_for_update() if lock else q).scalar_one_or_none()
    if not o:
        raise HTTPException(404, 'not_found')
    return o


@router.get('/shop/orders/{no}')
def shop_order(no: str, k: ApiKey = Depends(api_key), db: DB = Depends(get_db)):
    return {'shop_order': shop_order_json(my_shop_order(db, k, no))}


@router.post('/shop/orders/{no}/reveal')
def shop_reveal(no: str, request: Request, k: ApiKey = Depends(secret_key), db: DB = Depends(get_db)):
    o = my_shop_order(db, k, no, lock=True)
    try:
        items = cards.reveal(db, o, client_ip(request))
    except cards.CardError as e:
        raise shop_error(e)
    db.commit()
    return {'no': o.no, 'items': items}


# ---------- documentation: the AI guide and the OpenAPI spec (no key needed) ----------

_docs = {}


def guide_text():
    """Render the public /api/v1/llms.txt guide with this site's addresses."""
    if 'guide' not in _docs:
        import os
        raw = open(os.path.join(os.path.dirname(__file__), 'llms.md'), encoding='utf-8').read()
        _docs['guide'] = raw.replace('{base}', settings.site_url + '/api/v1').replace('{site}', settings.site_url)
    return _docs['guide']


def openapi_spec():
    """OpenAPI 3.1 for the v1 endpoints: request bodies, parameters and headers come from the code above, response
    shapes from v1_schema (which tests check against real responses)."""
    if 'openapi' in _docs:
        return _docs['openapi']
    from fastapi.openapi.utils import get_openapi
    from . import v1_schema as S
    spec = get_openapi(title='macyun API', version='1.0.0', routes=[r for r in router.routes if getattr(r, 'include_in_schema', True)],
                       description='Order, renew and manage rented Mac mini and Mac Studio machines, and buy Claude activation and '
                                   'ready-made accounts from the shop. The complete guide, written '
                                   'for people and AI assistants: ' + settings.site_url + '/api/v1/llms.txt',
                       servers=[{'url': settings.site_url}])
    comps = spec.setdefault('components', {})
    schemas = comps.setdefault('schemas', {})
    for m in S.MODELS:
        js = m.model_json_schema(ref_template='#/components/schemas/{model}')
        for name, sub in js.pop('$defs', {}).items():
            schemas[name] = sub
        schemas[m.__name__] = js
    comps['securitySchemes'] = {'apiKey': {'type': 'http', 'scheme': 'bearer', 'description': 'An API key: mcy_live_…'}}
    comps['securitySchemes']['webhookSignature'] = {
        'type': 'apiKey', 'in': 'header', 'name': 'Macyun-Signature',
        'description': 'Use the endpoint signing secret as the HMAC-SHA256 key. Sign the ASCII Unix timestamp, a dot, '
                       'and the raw request body. Compare the lowercase hex digest with v1 in constant time and '
                       'reject timestamps more than 300 seconds from the current time.',
    }
    spec['security'] = [{'apiKey': []}]
    spec['webhooks'] = S.webhook_operations()
    for name in ('SpecV1', 'OrderV1'):
        schemas[name]['properties']['ai']['items'] = {
            'type': 'object',
            'properties': {
                'provider': {'type': 'string', 'enum': list(pricing.catalog()['ai'])},
                'tier': {'type': 'integer', 'description': 'Use the tier for this provider from the catalog'},
                'ban_protection': {'type': 'boolean', 'default': False},
            },
            'required': ['provider', 'tier'],
            'additionalProperties': False,
        }
    err = {'description': 'Error: see the "error" code', 'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Error'}}}}
    for (method, path), (status, model, summary) in S.RESPONSES.items():
        op = spec['paths'][path][method]
        op['summary'] = summary
        op['responses'] = {str(status): {'description': 'OK', 'content': {'application/json': {'schema': {'$ref': '#/components/schemas/' + model.__name__}}}}}
        if method == 'post' and path in ('/api/v1/orders', '/api/v1/devices/{device_id}/renew', '/api/v1/shop/orders'):
            dry = 'ShopDryRun' if path.startswith('/api/v1/shop/') else 'DryRun'
            op['x-required-unless-dry-run'] = {'header': ['Idempotency-Key'], 'body': ['max_total']}
            op['responses']['200'] = {'description': 'A repeat of an earlier request with the same Idempotency-Key, or a dry_run',
                                      'content': {'application/json': {'schema': {'oneOf': [{'$ref': '#/components/schemas/' + model.__name__},
                                                                                            {'$ref': '#/components/schemas/' + dry}]}}}}
            for prm in op.get('parameters', []):
                if prm['name'].lower() == 'idempotency-key':
                    prm['description'] = 'Required unless dry_run is true. A new UUID per purchase; the same value when retrying it.'
        if method == 'get' or path.endswith('/quote'):
            op['x-macyun-scope'] = 'read'
        elif '/webhooks' in path:
            op['x-macyun-scope'] = 'hooks'
        elif path.endswith(('/reset', '/reboot')):
            op['x-macyun-scope'] = 'device'
        elif path.endswith('/reveal'):
            op['x-macyun-scope'] = 'secret'
        else:
            op['x-macyun-scope'] = 'order'
        for code in ('400', '401', '402', '403', '404', '405', '409', '429', '500', '503'):
            op['responses'].setdefault(code, err)
        op['responses']['401'] = dict(err, headers={'WWW-Authenticate': {'schema': {'type': 'string'}, 'example': 'Bearer'}})
        for code in ('429', '503'):
            op['responses'][code] = dict(err, headers={'Retry-After': {'description': 'Seconds to wait when supplied',
                                                                      'schema': {'type': 'integer', 'minimum': 1}}})
    _docs['openapi'] = spec
    return spec


@router.get('/openapi.json', include_in_schema=False)
@router.head('/openapi.json', include_in_schema=False)
def openapi_json(request: Request):
    ratelimit.hit('v1:docs:' + ratelimit.ip_key(client_ip(request)), 60, 60)
    from fastapi.responses import JSONResponse
    return JSONResponse(openapi_spec(), headers={'Cache-Control': 'public, max-age=300'})


@router.get('/llms.txt', include_in_schema=False)
@router.head('/llms.txt', include_in_schema=False)
def llms_txt(request: Request):
    ratelimit.hit('v1:docs:' + ratelimit.ip_key(client_ip(request)), 60, 60)
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(guide_text(), media_type='text/markdown; charset=utf-8', headers={'Cache-Control': 'public, max-age=300'})
