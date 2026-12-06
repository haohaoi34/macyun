"""易支付 (Epay) v1 protocol: page-jump payment through submit.php, asynchronous result through notify_url.

Signature: take every parameter except sign and sign_type, drop empty values, sort by name (ASCII),
join as k=v&k=v without URL-encoding, append the merchant KEY, MD5, lower-case hex."""
import hashlib
import hmac
from urllib.parse import urlencode

from . import net


def sign(params: dict, key: str) -> str:
    items = sorted((k, str(v)) for k, v in params.items() if k not in ('sign', 'sign_type') and v not in (None, ''))
    raw = '&'.join('%s=%s' % kv for kv in items) + key
    return hashlib.md5(raw.encode('utf-8')).hexdigest()


def verify(params: dict, key: str) -> bool:
    given = str(params.get('sign') or '')
    return bool(key) and len(given) == 32 and given.isascii() and hmac.compare_digest(given.lower(), sign(params, key))


def pay_url(gateway: str, pid: str, key: str, *, method, out_trade_no, name, money_fen, notify_url, return_url, sitename=''):
    params = {
        'pid': pid, 'type': method, 'out_trade_no': out_trade_no, 'notify_url': notify_url, 'return_url': return_url,
        'name': name, 'money': '%d.%02d' % divmod(money_fen, 100), 'sitename': sitename,
    }
    params['sign'] = sign(params, key)
    params['sign_type'] = 'MD5'
    base = gateway if gateway.endswith('.php') else gateway.rstrip('/') + '/submit.php'
    return base + '?' + urlencode({k: v for k, v in params.items() if v != ''})


def api_url(gateway: str) -> str:
    """The merchant API (api.php) next to the gateway's submit.php."""
    if gateway.endswith('.php'):
        return gateway.rsplit('/', 1)[0] + '/api.php'
    return gateway.rstrip('/') + '/api.php'


def query(gateway: str, pid: str, key: str, out_trade_no: str):
    """Ask the gateway itself about an order (act=order). The order dict, or None when the gateway cannot be reached or
    does not know the order. A paid order has code 1 and status 1."""
    url = api_url(gateway)
    params = {'act': 'order', 'pid': pid, 'key': key, 'out_trade_no': out_trade_no}
    try:
        # Niman's V1 API reads only query parameters. Limit this exception to its HTTPS endpoint.
        if url == 'https://api.niman.cn/api.php':
            j = net.fetch_json('GET', url + '?' + urlencode(params), require_success=True)
        else:
            j = net.fetch_json('POST', url, form=params, require_success=True)
    except net.NetError:
        return None
    if not isinstance(j, dict) or str(j.get('code')) != '1':
        return None
    return j


def fen(money: str) -> int:
    """'856.80' -> 85680; raises ValueError on anything else."""
    money = str(money).strip()
    whole, _, frac = money.partition('.')
    if not whole.isascii() or not whole.isdigit() or len(whole) > 10 or (frac and
            (not frac.isascii() or not frac.isdigit() or len(frac) > 2)):
        raise ValueError(money)
    return int(whole) * 100 + int((frac + '00')[:2])
