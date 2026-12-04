"""USDT (and other stablecoin) payments through a self-hosted epusdt gateway (github.com/GMWalletApp/epusdt), using its
GMPay merchant API:

  create   POST {base}/payments/gmpay/v1/order/create-transaction   (form fields, HMAC-SHA256 'signature')
  notify   epusdt POSTs JSON to our notify_url when the payment is confirmed on chain; we answer 'ok'
  status   GET  {base}/pay/check-status/{trade_id}                    (public; 2 = paid)

Signature: drop 'signature' and empty values, sort the field names (ASCII), join 'key=value' with '&', HMAC-SHA256
with the merchant secret key, lowercase hex. Amounts are sent in US dollars ('usd'); epusdt converts them to the
token at its own rate and shows the customer a checkout page where they pick the network (unless the back office
fixes token and network)."""
import hashlib
import hmac
import json
import logging
import re
import urllib.parse
from decimal import Decimal

from . import net

log = logging.getLogger('macyun.epusdt')
TIMEOUT = 8
DECIMAL_TEXT = re.compile(r'[0-9]{1,12}(?:\.[0-9]{1,18})?')
SIGNATURE = re.compile(r'[a-fA-F0-9]{64}')
NUMERIC_FIELDS = {'amount', 'actual_amount', 'status'}


class GatewayError(Exception):
    pass


def canonical(params: dict):
    items = sorted((str(k), v) for k, v in params.items() if k != 'signature' and v is not None and str(v) != '')
    return '&'.join('%s=%s' % (k, v) for k, v in items)


def sign(params: dict, key: str):
    return hmac.new(key.encode(), canonical(params).encode(), hashlib.sha256).hexdigest()


def dollars(cents: int):
    """9990 -> '99.90' (sent as a form string, so the signed text is exactly what epusdt reads)."""
    return '%d.%02d' % divmod(int(cents), 100)


def _call(method, url, data=None):
    try:
        return net.fetch_json(method, url, form=data, timeout=TIMEOUT, require_success=True)
    except net.NetError as e:
        raise GatewayError('unreachable: %s' % e)


def create(base, pid, key, order_id, cents, notify_url, redirect_url, name, token='', network=''):
    """Open a payment. Returns {'trade_id', 'payment_url', 'expiration_time', 'actual_amount', 'token'}."""
    params = {'pid': str(pid), 'order_id': order_id, 'currency': 'usd', 'amount': dollars(cents), 'notify_url': notify_url,
              'redirect_url': redirect_url, 'name': name}
    if token and network:                       # both or neither: neither lets the customer choose on the checkout page
        params.update(token=token, network=network)
    params['signature'] = sign(params, key)
    j = _call('POST', base.rstrip('/') + '/payments/gmpay/v1/order/create-transaction', params)
    d = j.get('data') if isinstance(j, dict) else None
    if not isinstance(d, dict) or j.get('status_code') != 200 or not d.get('payment_url') or not d.get('trade_id'):
        log.warning('epusdt create failed for %s: %s %s', order_id, j.get('status_code') if isinstance(j, dict) else '?',
                    (j.get('message') if isinstance(j, dict) else '')[:200])
        raise GatewayError('create failed')
    url = str(d['payment_url'])
    if not url.startswith(base.rstrip('/') + '/'):
        raise GatewayError('unexpected payment url')   # never send customers anywhere but our own gateway
    if d.get('order_id') is not None and str(d['order_id']) != order_id:
        raise GatewayError('unexpected merchant order')
    return {'trade_id': str(d['trade_id']), 'payment_url': url, 'expiration_time': d.get('expiration_time'),
            'actual_amount': d.get('actual_amount'), 'token': d.get('token'), 'network': d.get('network'),
            'receive_address': d.get('receive_address')}


def parse_notify(raw: bytes):
    """The callback body with every number kept as the exact text epusdt sent, which is what it signed."""
    def fields(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs) or len(pairs) > 32:
            raise ValueError('invalid callback fields')
        return obj

    data = json.loads(raw, parse_float=str, parse_int=str, object_pairs_hook=fields)
    if not isinstance(data, dict) or any(not isinstance(v, (str, type(None))) for v in data.values()):
        raise ValueError('not an object')
    return {k: v or '' for k, v in data.items()}


def verify(data: dict, key: str):
    """The signature is checked over the exact field texts; a second form with numbers normalised (100.00 -> 100)
    covers gateways that sign parsed values."""
    got = str(data.get('signature') or '')
    if not key or not SIGNATURE.fullmatch(got):
        return False
    if hmac.compare_digest(sign(data, key), got.lower()):
        return True
    norm = {k: format(Decimal(v).normalize(), 'f') if k in NUMERIC_FIELDS and DECIMAL_TEXT.fullmatch(v) else v
            for k, v in data.items()}
    return hmac.compare_digest(sign(norm, key), got.lower())


def trade_status(base, trade_id):
    """Load the provider's view of the trade independently of the callback."""
    try:
        j = _call('GET', base.rstrip('/') + '/pay/check-status/' + urllib.parse.quote(trade_id, safe=''))
    except GatewayError:
        return None
    d = j.get('data') if isinstance(j, dict) else None
    if not isinstance(d, dict) or str(d.get('trade_id')) != trade_id:
        return None
    return d


def same_amount(text, cents):
    text = str(text)
    return bool(DECIMAL_TEXT.fullmatch(text) and Decimal(text) == Decimal(cents) / 100)


def amount_at_least(actual, expected):
    actual, expected = str(actual), str(expected)
    return bool(DECIMAL_TEXT.fullmatch(actual) and DECIMAL_TEXT.fullmatch(expected) and Decimal(actual) >= Decimal(expected))
