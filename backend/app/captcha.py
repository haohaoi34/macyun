"""Cloudflare Turnstile: the bot check on the forms bots abuse (sign-up and reset codes, sign-up, sign-in, tickets and
colocation requests). Switched on in the back office (运营设置) with the site key and secret from the Cloudflare
dashboard. The page shows the widget and sends its one-time token as "captcha"; we ask Cloudflare whether it is good.

Off (or not configured): nothing is checked. Cloudflare unreachable: the request goes through (rate limits still
apply) and the admins get one security message, so a Cloudflare outage never locks every customer out."""
import logging

from fastapi import HTTPException, Request

from . import net, notify, store
from .security import client_ip

log = logging.getLogger('macyun.captcha')
VERIFY = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'


def enabled(db):
    return store.get(db, 'turnstile_on') == '1' and bool(store.get(db, 'turnstile_site_key')) and bool(store.get(db, 'turnstile_secret'))


def site_key(db):
    """The public key the pages need, or None when the check is off."""
    return store.get(db, 'turnstile_site_key') if enabled(db) else None


def check(db, request: Request, token, action=None):
    """Raise 400 captcha_failed unless Cloudflare confirms the token (or the check is off)."""
    if not enabled(db):
        return
    token = (token or '').strip()
    if not token or len(token) > 2048:
        raise HTTPException(400, 'captcha_failed')
    form = {'secret': store.get(db, 'turnstile_secret'), 'response': token, 'remoteip': client_ip(request)}
    try:
        r = net.fetch_json('POST', VERIFY, form=form, timeout=6)
    except net.NetError as e:
        log.warning('turnstile unreachable: %s', e)
        notify.security_once('turnstile-down', '<b>人机验证暂时联系不上 Cloudflare</b>\n验证请求失败（%s），这段时间的注册和登录没有经过人机验证，'
                             '频率限制仍然有效。' % notify.e(str(e)), minutes=60)
        return
    if not isinstance(r, dict) or not r.get('success'):
        codes = r.get('error-codes') if isinstance(r, dict) else None
        if codes and any(c in ('invalid-input-secret', 'missing-input-secret') for c in codes):
            # our own configuration is wrong: do not lock customers out for it
            notify.security_once('turnstile-secret', '<b>人机验证的密钥不对</b>\nCloudflare 说 Turnstile 密钥无效。请到后台「运营设置」检查，'
                                 '修好之前不做人机验证。', minutes=60)
            return
        raise HTTPException(400, 'captcha_failed')
    if action and r.get('action') and r['action'] != action:
        raise HTTPException(400, 'captcha_failed')
