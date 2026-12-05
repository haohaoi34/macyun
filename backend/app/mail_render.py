"""The HTML version of every email, plus the plain-text version that goes with it.

The wording lives in mail_texts (written for each language) as plain text. This module turns that text into a white,
Apple-style email without asking the writers for markup:
  * a paragraph that ends with a link on its own line becomes a button; a short lead-in such as "Track your order:"
    becomes the button's label, a longer one stays as a sentence and the button gets a label for that page;
  * "Label: {value}" lines whose label appears in the templates (IP address, Browser, Amount paid…) become a small table;
  * a verification code gets its own box, a staff reply is shown as a quote.
Everything is escaped here; only our own links become links. Email clients ignore most CSS, so styles are inline and
tables do the layout; there is deliberately no dark version (`color-scheme: light only`)."""
import base64
import hashlib
import hmac
import re
from html import escape

from .config import settings
from .mail_texts import T
from .mail_ui import U

INK, SUB, FAINT, LINE, WELL, BLUE, LINK = '#1d1d1f', '#6e6e73', '#86868b', '#d2d2d7', '#f5f5f7', '#0071e3', '#0066cc'
_BASE = "-apple-system,BlinkMacSystemFont,'SF Pro Text','Helvetica Neue','Segoe UI',Arial"
FONTS = {
    'zh-CN': _BASE + ",'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif",
    'zh-TW': _BASE + ",'PingFang TC','Microsoft JhengHei',sans-serif",
    'ja': _BASE + ",'Hiragino Sans','Hiragino Kaku Gothic ProN','Yu Gothic',Meiryo,sans-serif",
    'ko': _BASE + ",'Apple SD Gothic Neo','Malgun Gothic',sans-serif",
}
MONO = "'SF Mono',ui-monospace,Menlo,Consolas,monospace"
HTML_LANG = {'zh-CN': 'zh-Hans', 'zh-TW': 'zh-Hant'}
QUOTE = 'quote'                 # stands for a staff reply inside the text until it is rendered
URL = re.compile(r'https?://[^\s<>"]+')
_FACT = re.compile(r'^([^:：{}\n]{1,40}?)\s?[:：]\s*\{\w+\}$')
_FACT_LINE = re.compile(r'^([^:：\n]{1,40}?)\s?[:：]\s*(\S.*)$')


def font(lang):
    return FONTS.get(lang, _BASE + ',sans-serif')


def _labels():
    """For each language, the 'Label:' parts of lines like 'IP address: {ip}' in the templates."""
    out = {}
    for lang, t in T.items():
        s = set()
        for k, v in t.items():
            if k.endswith('_subject') or k == 'footer':
                continue
            for line in v.split('\n'):
                m = _FACT.match(line.strip())
                if m:
                    s.add(m.group(1).strip())
        out[lang] = s
    return out


LABELS = _labels()


# ---------- signed links for email settings ----------

def sign(uid, key):
    mac = hmac.new(settings.secret_key.encode(), ('mail:%d:%s' % (uid, key)).encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac[:18]).decode()


def signed_ok(uid, key, sig):
    try:
        return hmac.compare_digest(sign(int(uid), key), sig or '')
    except (TypeError, ValueError):
        return False


def unsubscribe_url(uid, key):
    return '%s/api/mail/unsubscribe?u=%d&k=%s&s=%s' % (settings.site_url, uid, key, sign(uid, key))


def prefs_url(uid):
    return '%s/api/mail/prefs?u=%d&s=%s' % (settings.site_url, uid, sign(uid, 'prefs'))


# ---------- text to blocks ----------

def _short(lang, s):
    """A lead-in like 'See your devices:' that can be the button's own label."""
    s = s.strip()
    if '\n' in s or not s.endswith((':', '：')):
        return False
    s = s.rstrip(':：').strip()
    limit = 16 if lang in ('zh-CN', 'zh-TW', 'ja') else 20 if lang == 'ko' else 36
    return 0 < len(s) <= limit and not re.search(r'[。.!?！？;；](\s|$)|[，,、]', s)


def _close(s):
    """A lead-in sentence that pointed at a link now points at a button: end it like a sentence."""
    s = s.rstrip()
    if s.endswith('：'):
        return s[:-1] + '。'
    if s.endswith(' :'):
        return s[:-2] + '.'
    if s.endswith(':'):
        return s[:-1] + '.'
    return s


def _site_link(url):
    home = settings.site_url.rstrip('/')
    return url == home or url.startswith(home + '/')


def button_label(lang, url):
    u = U[lang]
    if '/admin' in url:
        return '打开后台'
    for part, key in (('tab=balance', 'btn_balance'), ('tab=api', 'btn_api'), ('tab=tickets', 'btn_tickets'), ('/account/', 'btn_devices'),
                      ('/login/', 'btn_login'), ('/register/', 'btn_register'), ('/orders/', 'btn_order'), ('/cards/order/', 'btn_order'), ('/support/', 'btn_support'), ('/developers/', 'btn_docs')):
        if part in url:
            return u[key]
    return u['btn_site']


def blocks(lang, text, admin=False):
    """('p', text) · ('facts', [(label, value)]) · ('button', label, url) · ('quote',) in reading order."""
    labels = LABELS.get(lang, set())
    out = []
    for para in re.split(r'\n{2,}', text.strip()):
        lines = [l.rstrip() for l in para.split('\n') if l.strip()]
        if not lines:
            continue
        if lines == [QUOTE]:
            out.append(('quote',))
            continue
        url = None
        last_line = lines[-1].strip()
        if URL.fullmatch(last_line) and _site_link(last_line):
            url = last_line
            lines.pop()
        prose, facts = [], []

        def flush():
            if prose:
                out.append(('p', '\n'.join(prose)))
                prose.clear()
            if facts:
                out.append(('facts', list(facts)))
                facts.clear()
        for line in lines:
            m = _FACT_LINE.match(line.strip())
            is_fact = m and (m.group(1).strip() in labels if not admin else len(m.group(1).strip()) <= 12 and not URL.match(m.group(1)))
            if is_fact:
                if prose:
                    out.append(('p', '\n'.join(prose)))
                    prose.clear()
                facts.append((m.group(1).strip(), m.group(2).strip()))
            else:
                if facts:
                    out.append(('facts', list(facts)))
                    facts.clear()
                prose.append(line)
        if url:
            label = None
            if prose and len(prose) == 1 and _short(lang, prose[0]) and not facts:
                label = prose.pop().strip().rstrip(':：').strip()
            elif prose:
                prose[-1] = _close(prose[-1])
            flush()
            out.append(('button', label or button_label(lang, url), url))
        else:
            flush()
    return out


# ---------- HTML ----------

def _shown(url):
    return re.sub(r'^https?://', '', url).rstrip('/')


def inline(text):
    """Escape, link our URLs, keep line breaks."""
    parts, last = [], 0
    for m in URL.finditer(text):
        parts.append(escape(text[last:m.start()]))
        u = m.group(0).rstrip('.,;:)）。')
        tail = m.group(0)[len(u):]
        if _site_link(u):
            parts.append('<a href="%s" style="color:%s;text-decoration:none">%s</a>%s' % (escape(u), LINK, escape(_shown(u)), escape(tail)))
        else:
            parts.append(escape(m.group(0)))
        last = m.end()
    parts.append(escape(text[last:]))
    return ''.join(parts).replace('\n', '<br>')


def _p(html_text, f, size=17, color=INK, margin='0 0 20px'):
    return '<p style="margin:%s;font-family:%s;font-size:%dpx;line-height:1.53;color:%s">%s</p>' % (margin, f, size, color, html_text)


def _facts(rows, f):
    tr = ''.join(
        '<tr><td valign="top" style="padding:7px 16px 7px 0;font-family:%s;font-size:14px;line-height:1.45;color:%s;white-space:nowrap">%s</td>'
        '<td valign="top" style="padding:7px 0;font-family:%s;font-size:14px;line-height:1.45;color:%s;font-weight:600;word-break:break-word">%s</td></tr>'
        % (f, SUB, escape(k), f, INK, inline(v)) for k, v in rows)
    return ('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;background:%s;border-radius:12px">'
            '<tr><td style="padding:12px 20px"><table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%%">%s</table></td></tr></table>'
            % (WELL, tr))


def _button(label, url, f, primary):
    if not primary:
        return _p('<a href="%s" style="color:%s;text-decoration:none;font-weight:600">%s</a>' % (escape(url), LINK, escape(label)), f)
    return ('<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:4px 0 28px"><tr>'
            '<td align="center" bgcolor="%s" style="border-radius:980px;background:%s">'
            '<a href="%s" style="display:inline-block;padding:12px 24px;font-family:%s;font-size:17px;line-height:1.2;font-weight:400;'
            'color:#ffffff;text-decoration:none;border-radius:980px">%s</a></td></tr></table>' % (BLUE, BLUE, escape(url), f, escape(label)))


def _code(code, f):
    return ('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;background:%s;border-radius:14px">'
            '<tr><td align="center" style="padding:26px 16px;font-family:%s;font-size:36px;line-height:1;font-weight:600;letter-spacing:8px;color:%s">%s</td></tr></table>'
            % (WELL, MONO, INK, escape(code)))


def _quote(text, f):
    return ('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px">'
            '<tr><td style="padding:16px 20px;background:%s;border-radius:12px;font-family:%s;font-size:16px;line-height:1.55;color:%s">%s</td></tr></table>'
            % (WELL, f, INK, inline(text)))


def heading_of(subject, code=None):
    """(headline, small line under it): the subject without the brand prefix or the code, and an order number in
    trailing brackets moved to its own line."""
    h = re.sub(r'^(【macyun】|\[macyun\]\s*|\[macyun 后台\]\s*)', '', subject).strip()
    if code:
        h = re.sub(r'\s*[:：]?\s*%s\s*$' % re.escape(code), '', h)
    m = re.match(r'^(.*?)\s*[（(]([^（）()]*\d{6,}[^（）()]*)[）)]\s*$', h)
    if m and m.group(1):
        return m.group(1), m.group(2).strip()
    return h, None


def preheader_of(bl, code=None):
    for b in bl:
        if b[0] == 'p':
            s = re.sub(r'\s+', ' ', URL.sub('', b[1])).strip()
            return s[:140]
    return ''


def render_html(lang, subject, hello, body, footer_lines, *, code=None, quote=None, admin=False):
    """footer_lines: (html, …) already escaped, shown small under a hairline."""
    f = font(lang)
    bl = blocks(lang, body, admin=admin)
    parts = []
    if hello:
        parts.append(_p(inline(hello), f))
    if code:
        parts.append(_code(code, f))
    first_button = True
    for b in bl:
        if b[0] == 'p':
            parts.append(_p(inline(b[1]), f))
        elif b[0] == 'facts':
            parts.append(_facts(b[1], f))
        elif b[0] == 'quote':
            parts.append(_quote(quote or '', f))
        elif b[0] == 'button':
            parts.append(_button(b[1], b[2], f, first_button))
            first_button = False
    heading, under = heading_of(subject, code)
    pre = preheader_of(bl, code)
    under_html = ('<p style="margin:-16px 0 24px;font-family:%s;font-size:15px;line-height:1.4;color:%s">%s</p>' % (f, SUB, escape(under))
                  if under else '')
    foot = ''.join('<p style="margin:0 0 10px;font-family:%s;font-size:12px;line-height:1.6;color:%s">%s</p>' % (f, FAINT, x) for x in footer_lines if x)
    home = settings.site_url
    page = _layout(lang, subject, pre, f, heading, under_html, parts, foot, home)
    if lang == 'ko':                 # Korean breaks lines between words, not inside them
        page = page.replace('font-family:', 'word-break:keep-all;font-family:')
    return page


def _layout(lang, subject, pre, f, heading, under_html, parts, foot, home):
    return '''<!DOCTYPE html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="x-apple-disable-message-reformatting">
<meta name="format-detection" content="telephone=no,date=no,address=no,email=no">
<meta name="color-scheme" content="light only">
<meta name="supported-color-schemes" content="light only">
<title>%(title)s</title>
<style>
:root{color-scheme:light only;supported-color-schemes:light only}
body{margin:0;padding:0;background:#ffffff}
a{color:%(link)s}
@media (max-width:620px){.wrap{padding:28px 20px 40px!important}.h1{font-size:26px!important}}
</style>
</head>
<body style="margin:0;padding:0;background:#ffffff">
<div style="display:none;max-height:0;max-width:0;overflow:hidden;opacity:0;mso-hide:all;font-size:1px;line-height:1px;color:#ffffff">%(pre)s%(pad)s</div>
<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%%;max-width:600px">
<tr><td class="wrap" style="padding:40px 32px 48px">
<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0">
<tr><td style="padding:0 0 28px;border-bottom:1px solid %(line)s">
<a href="%(home)s" style="font-family:%(f)s;font-size:21px;line-height:1;font-weight:600;letter-spacing:-0.2px;color:%(ink)s;text-decoration:none">macyun</a>
</td></tr>
<tr><td style="padding:36px 0 8px">
<h1 class="h1" style="margin:0 0 24px;font-family:%(f)s;font-size:30px;line-height:1.2;font-weight:600;letter-spacing:-0.3px;color:%(ink)s">%(heading)s</h1>
%(under)s
%(body)s
</td></tr>
<tr><td style="padding:24px 0 0;border-top:1px solid %(line)s">
%(foot)s
</td></tr>
</table>
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>''' % {'lang': HTML_LANG.get(lang, lang), 'title': escape(subject), 'link': LINK, 'pre': escape(pre),
              'pad': '&#847;&zwnj;&nbsp;' * 60, 'line': LINE, 'home': escape(home), 'f': f, 'ink': INK, 'heading': escape(heading),
              'under': under_html, 'body': '\n'.join(parts), 'foot': foot}


# ---------- the whole message ----------

def compose(lang, *, to, subject, hello, body, footer, kind, user_id=None, pref=None, code=None, quote=None, admin=False, guest=False):
    """Returns (plain text, HTML). footer: the support sentence from mail_texts (plain text). guest: the address has only
    bought without an account, so it is not "your account's address" yet."""
    if admin:
        text = body + '\n'
        html = render_html('zh-CN', subject, None, body, [], admin=True)
        return text, html
    u = U[lang]
    why = u['why_account' if user_id and not guest else 'why_address'].format(email=to)
    plain_body = body.replace(QUOTE, quote or '')
    text_parts = [hello, plain_body, '—\nmacyun', footer, why]
    colon = '：' if lang in ('zh-CN', 'zh-TW', 'ja') else ' : ' if lang == 'fr' else ': '
    if user_id and pref:
        text_parts.append('%s %s%s%s' % (u['unsub_q'], u['unsub'], colon, unsubscribe_url(user_id, pref)))
    if user_id:
        text_parts.append('%s%s%s' % (u['prefs'], colon, prefs_url(user_id)))
    text = '\n\n'.join(p for p in text_parts if p) + '\n'

    foot = [inline(footer), escape(why)]
    if user_id:
        line = '<a href="%s" style="color:%s;text-decoration:none">%s</a>' % (escape(prefs_url(user_id)), LINK, escape(u['prefs']))
        if pref:
            line = '%s <a href="%s" style="color:%s;text-decoration:none">%s</a>&nbsp;&nbsp;&nbsp;%s' % (
                escape(u['unsub_q']), escape(unsubscribe_url(user_id, pref)), LINK, escape(u['unsub']), line)
        foot.append(line)
    foot.append('<a href="%s" style="color:%s;text-decoration:none">%s</a>' % (escape(settings.site_url), FAINT, escape(_shown(settings.site_url))))
    html = render_html(lang, subject, hello, body, foot, code=code, quote=quote)
    return text, html
