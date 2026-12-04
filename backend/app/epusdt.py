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
import urllib.parse
from decimal import Decimal

from . import net

log = logging.getLogger('macyun.epusdt')
TIMEOUT = 8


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
        return net.fetch_json(method, url, form=data, timeout=TIMEOUT)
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
    return {'trade_id': str(d['trade_id']), 'payment_url': url, 'expiration_time': d.get('expiration_time'),
            'actual_amount': d.get('actual_amount'), 'token': d.get('token')}


def parse_notify(raw: bytes):
    """The callback body with every number kept as the exact text epusdt sent, which is what it signed."""
    data = json.loads(raw, parse_float=str, parse_int=str)
    if not isinstance(data, dict):
        raise ValueError('not an object')
    return {k: ('' if v is None else v if isinstance(v, str) else json.dumps(v)) for k, v in data.items()}


def verify(data: dict, key: str):
    """The signature is checked over the exact field texts; a second form with numbers normalised (100.00 -> 100)
    covers gateways that sign parsed values."""
    got = str(data.get('signature') or '')
    if not key or len(got) != 64:
        return False
    if hmac.compare_digest(sign(data, key), got.lower()):
        return True
    norm = {}
    for k, v in data.items():
        try:
            d = Decimal(v)
            norm[k] = format(d.normalize(), 'f') if d == d.to_integral() or '.' in v else v
        except Exception:
            norm[k] = v
    return hmac.compare_digest(sign(norm, key), got.lower())


def paid_status(base, trade_id):
    """Ask the gateway itself whether the trade is paid (a second check besides the signature). None when unreachable."""
    try:
        j = _call('GET', base.rstrip('/') + '/pay/check-status/' + urllib.parse.quote(trade_id, safe=''))
    except GatewayError:
        return None
    d = j.get('data') if isinstance(j, dict) else None
    if not isinstance(d, dict) or str(d.get('trade_id')) != trade_id:
        return None
    return str(d.get('status')) == '2'


def same_amount(text, cents):
    try:
        return Decimal(text) == Decimal(int(cents)) / 100
    except Exception:
        return False
