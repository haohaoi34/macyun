"""Email settings without signing in, from the links in every customer email.

/api/mail/prefs?u=&s=           the three optional kinds of email, switched on or off
/api/mail/unsubscribe?u=&k=&s=  one kind: a page with a button (GET changes nothing: mail scanners open links), and
                                RFC 8058 one-click (mail clients POST "List-Unsubscribe=One-Click" to the same address)
The signature (mail_render.sign) is the only credential: it says which customer and which kind, nothing more.
These pages are plain server-rendered HTML with no script."""
from html import escape

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session as DB

from .. import mail_render, mailer, ratelimit
from ..db import get_db
from ..mail_ui import U
from ..models import AuditLog, User
from ..security import client_ip

router = APIRouter(prefix='/api/mail')

CSP = "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
NAMES = {'expiry': 'pref_expiry', 'signin': 'pref_signin', 'service': 'pref_service'}


def _lang(request, user=None):
    if user is not None:
        return mailer.lang_of(user.lang)
    al = (request.headers.get('accept-language') or '').split(',')[0].strip()
    return mailer.lang_of(al) if al else 'en'


def _page(lang, title, inner, status=200):
    f = mail_render.font(lang)
    html = '''<!DOCTYPE html>
<html lang="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light only">
<title>%s · macyun</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#fff;color:#1d1d1f;font-family:%s;-webkit-font-smoothing:antialiased}
main{max-width:600px;margin:0 auto;padding:40px 24px 64px}
.brand{display:block;padding-bottom:28px;border-bottom:1px solid #d2d2d7;font-size:21px;font-weight:600;letter-spacing:-.2px;color:#1d1d1f;text-decoration:none}
h1{margin:36px 0 12px;font-size:32px;line-height:1.15;font-weight:600;letter-spacing:-.3px}
p{margin:0 0 20px;font-size:17px;line-height:1.53}
.sub{color:#6e6e73}
.small{font-size:14px;line-height:1.43;color:#6e6e73}
.opt{display:flex;gap:16px;align-items:flex-start;padding:18px 0;border-top:1px solid #e8e8ed;cursor:pointer}
.opt:last-of-type{border-bottom:1px solid #e8e8ed}
.opt input{flex:none;width:22px;height:22px;margin:2px 0 0;accent-color:#0071e3}
.opt b{display:block;font-size:17px;font-weight:600;line-height:1.3;color:#1d1d1f}
.opt>span{display:block;min-width:0}
.opt span span{display:block;margin-top:4px;font-size:14px;line-height:1.43;color:#6e6e73}
.btn{display:inline-block;margin:24px 0 8px;padding:12px 24px;border:0;border-radius:980px;background:#0071e3;color:#fff;font:inherit;font-size:17px;cursor:pointer;text-decoration:none}
.btn:hover{background:#0077ed}
.btn:focus-visible,.opt input:focus-visible,a:focus-visible{outline:2px solid #0071e3;outline-offset:3px}
.ok{margin:24px 0 20px;padding:14px 18px;border-radius:12px;background:#f5f5f7;font-size:15px}
a{color:#0066cc;text-decoration:none}
a:hover{text-decoration:underline}
.foot{margin-top:40px;padding-top:20px;border-top:1px solid #d2d2d7;font-size:12px;color:#86868b}
</style>
</head>
<body>
<main>
<a class="brand" href="/">macyun</a>
<h1>%s</h1>
%s
<p class="foot"><a href="/">macyun.top</a></p>
</main>
</body>
</html>''' % (mail_render.HTML_LANG.get(lang, lang), escape(title), f, escape(title), inner)
    return HTMLResponse(html, status_code=status, headers={'Content-Security-Policy': CSP, 'Referrer-Policy': 'no-referrer',
                                                           'X-Robots-Tag': 'noindex'})


def _user(db, u, key, s):
    if not mail_render.signed_ok(u, key, s):
        return None
    return db.get(User, int(u))


def _bad(request, db, u):
    lang = _lang(request)
    t = U[lang]
    return _page(lang, t['page_title'], '<p>%s</p><p><a href="/">%s</a></p>' % (escape(t['bad_link']), escape(t['home'])), status=400)


def _limit(request):
    ratelimit.hit('mailpage:ip:' + ratelimit.ip_key(client_ip(request)), 60, 60)


def _prefs_form(lang, user, action, saved=False):
    t = U[lang]
    notify = user.notify or {}
    rows = ''.join(
        '<label class="opt"><input type="checkbox" name="%s" value="1"%s><span><b>%s</b><span>%s</span></span></label>' % (
            k, ' checked' if notify.get(k, True) else '', escape(t[NAMES[k]]), escape(t[NAMES[k] + '_d'])) for k in mailer.OPTIONAL)
    return ('<p class="sub">%s</p><form method="post" action="%s"><input type="hidden" name="save" value="1">%s'
            '<p class="small" style="margin-top:18px">%s</p><button class="btn" type="submit">%s</button></form>%s') % (
        escape(t['page_lead'].format(email=user.email)), escape(action), rows, escape(t['always']), escape(t['save']),
        '<p class="ok" role="status">%s</p>' % escape(t['saved']) if saved else '')


@router.get('/prefs', response_class=HTMLResponse)
def prefs_page(request: Request, u: str = '', s: str = '', db: DB = Depends(get_db)):
    _limit(request)
    user = _user(db, u, 'prefs', s)
    if user is None:
        return _bad(request, db, u)
    lang = _lang(request, user)
    return _page(lang, U[lang]['page_title'], _prefs_form(lang, user, '/api/mail/prefs?u=%d&s=%s' % (user.id, s)))


@router.post('/prefs', response_class=HTMLResponse)
async def prefs_save(request: Request, u: str = '', s: str = '', db: DB = Depends(get_db)):
    _limit(request)
    user = _user(db, u, 'prefs', s)
    if user is None:
        return _bad(request, db, u)
    form = await request.form()
    user.notify = {k: form.get(k) == '1' for k in mailer.OPTIONAL}
    db.add(AuditLog(actor_id=user.id, action='mail_prefs', target='user:%d' % user.id,
                    detail='%s · IP %s' % (', '.join('%s=%s' % (k, 'on' if v else 'off') for k, v in user.notify.items()), client_ip(request))))
    db.commit()
    lang = _lang(request, user)
    return _page(lang, U[lang]['page_title'], _prefs_form(lang, user, '/api/mail/prefs?u=%d&s=%s' % (user.id, s), saved=True))


@router.get('/unsubscribe', response_class=HTMLResponse)
def unsubscribe_page(request: Request, u: str = '', k: str = '', s: str = '', db: DB = Depends(get_db)):
    _limit(request)
    user = _user(db, u, k, s) if k in NAMES else None
    if user is None:
        return _bad(request, db, u)
    lang = _lang(request, user)
    t = U[lang]
    name = t[NAMES[k]]
    if not (user.notify or {}).get(k, True):
        inner = '<p class="ok" role="status">%s</p>' % escape(t['unsub_done'].format(name=name))
    else:
        inner = ('<p class="sub">%s</p><form method="post" action="/api/mail/unsubscribe?u=%d&amp;k=%s&amp;s=%s">'
                 '<button class="btn" type="submit">%s</button></form>') % (
            escape(t['unsub_lead'].format(email=user.email)), user.id, escape(k), escape(s), escape(t['unsub_btn']))
    inner += '<p><a href="/%s/account/?tab=settings">%s</a></p>' % (mailer.site_dir(lang), escape(t['manage']))
    return _page(lang, t['unsub_title'].format(name=name), inner)


@router.post('/unsubscribe', response_class=HTMLResponse)
def unsubscribe(request: Request, u: str = '', k: str = '', s: str = '', db: DB = Depends(get_db)):
    """The button on the page above, and one-click unsubscribe from the mail client (same address, any body)."""
    _limit(request)
    user = _user(db, u, k, s) if k in NAMES else None
    if user is None:
        return _bad(request, db, u)
    notify = dict(user.notify or {})
    if notify.get(k, True):
        notify[k] = False
        user.notify = notify
        db.add(AuditLog(actor_id=user.id, action='mail_unsubscribe', target='user:%d' % user.id, detail='%s · IP %s' % (k, client_ip(request))))
        db.commit()
    lang = _lang(request, user)
    t = U[lang]
    inner = '<p class="ok" role="status">%s</p><p><a href="/%s/account/?tab=settings">%s</a></p>' % (
        escape(t['unsub_done'].format(name=t[NAMES[k]])), mailer.site_dir(lang), escape(t['manage']))
    return _page(lang, t['page_title'], inner)
