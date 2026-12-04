"""Outgoing HTTP calls to the payment gateways and Telegram. Only https (http too in development), redirects are never
followed (a gateway that redirects is treated as unreachable), and every call has a short timeout."""
import json
import urllib.error
import urllib.parse
import urllib.request

from .config import settings


class NetError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def fetch(method, url, form=None, json_body=None, timeout=8, headers=None, require_success=False):
    """The response body as bytes. HTTP error statuses still return their body; network problems raise NetError."""
    scheme = urllib.parse.urlsplit(url).scheme
    if scheme != 'https' and not (settings.dev_mode and scheme == 'http'):
        raise NetError('refused: not https')
    data = None
    h = {'Accept': 'application/json', 'User-Agent': 'macyun/1'}
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        h['Content-Type'] = 'application/x-www-form-urlencoded'
    elif json_body is not None:
        data = json.dumps(json_body).encode()
        h['Content-Type'] = 'application/json'
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with _opener.open(req, timeout=timeout) as r:
            if require_success and not 200 <= r.status < 300:
                raise NetError('HTTP %d' % r.status)
            return r.read(1_000_000)
    except urllib.error.HTTPError as e:
        with e:
            if 300 <= e.code < 400:
                raise NetError('redirect refused') from None
            if require_success:
                raise NetError('HTTP %d' % e.code) from None
            return e.read(1_000_000)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise NetError(e.__class__.__name__)


def fetch_json(method, url, **kw):
    raw = fetch(method, url, **kw)
    try:
        return json.loads(raw)
    except ValueError:
        raise NetError('bad response')
