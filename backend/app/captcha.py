"""Verify Turnstile assertions for enabled public forms."""
import logging
from urllib.parse import urlsplit

from fastapi import HTTPException, Request

from . import net, notify, store
from .config import settings
from .security import client_ip

log = logging.getLogger('macyun.captcha')
VERIFY = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'


def enabled(db):
    return store.get(db, 'turnstile_on') == '1' and bool(store.get(db, 'turnstile_site_key')) and bool(store.get(db, 'turnstile_secret'))


def site_key(db):
    """The public key the pages need, or None when the check is off."""
    return store.get(db, 'turnstile_site_key') if enabled(db) else None


def check(db, request: Request, token, action=None):
    if store.get(db, 'turnstile_on') != '1':
        return
    if not enabled(db):
        _unavailable('configuration')
        return
    token = (token or '').strip()
    if not token or len(token) > 2048:
        raise HTTPException(400, 'captcha_failed')
    form = {'secret': store.get(db, 'turnstile_secret'), 'response': token, 'remoteip': client_ip(request)}
    try:
        r = net.fetch_json('POST', VERIFY, form=form, timeout=6, require_success=True)
    except net.NetError as e:
        log.warning('turnstile unreachable: %s', e)
        _unavailable('upstream')
        return
    if not isinstance(r, dict) or r.get('success') is not True:
        codes = r.get('error-codes') if isinstance(r, dict) else None
        if isinstance(codes, list) and any(c in ('invalid-input-secret', 'missing-input-secret', 'internal-error') for c in codes):
            _unavailable('provider_configuration')
            return
        raise HTTPException(400, 'captcha_failed')
    if settings.dev_mode and action and r.get('action') and r['action'] != action:
        raise HTTPException(400, 'captcha_failed')
    if not settings.dev_mode:
        host = urlsplit(settings.site_url).hostname
        if r.get('hostname') != host or (action and r.get('action') != action):
            raise HTTPException(400, 'captcha_failed')


def _unavailable(reason):
    notify.security_once('turnstile-' + reason, '<b>人机验证暂不可用</b>\n'
                         '请在运营设置中检查验证服务和站点配置。', minutes=60)
    if not settings.dev_mode:
        raise HTTPException(503, 'try_later', headers={'Retry-After': '60'})
