"""The product description written in the back office: a small, safe subset of Markdown.

    ## Heading            a section heading (### for a smaller one)
    plain lines           a paragraph; a single line break stays a line break, a blank line starts a new paragraph
    - item / * item       a bulleted list
    1. item               a numbered list
    **bold**              bold
    [text](https://…)     a link (http, https, mailto, or a path on this site such as /en/cards/)

Everything else is text: HTML typed into the box is shown as written, never run. The same function renders the shop
pages and the back office preview, so what the preview shows is what the page shows."""
import html
import re

_LINK = re.compile(r'\[([^\]\n]{1,200})\]\(([^)\s]{1,500})\)')
_BOLD = re.compile(r'\*\*(.+?)\*\*')
_OL = re.compile(r'^\d{1,3}[.)]\s+')
_UL = re.compile(r'^[-*•]\s+')
_SAFE_URL = re.compile(r'^(https?://[^\s<>"]+|mailto:[^\s<>"]+|/[^\s<>"]*)$', re.I)
MAX = 20000


def _inline(text):
    """One line of text: escaped, then **bold** and [links](url)."""
    out, last = [], 0
    for m in _LINK.finditer(text):
        out.append(_bold(html.escape(text[last:m.start()], quote=False)))
        label, url = m.group(1), m.group(2)
        if _SAFE_URL.match(url) and not url.startswith('//'):
            ext = url.lower().startswith(('http://', 'https://'))
            out.append('<a href="%s"%s>%s</a>' % (html.escape(url, quote=True), ' rel="nofollow noopener"' if ext else '',
                                                   _bold(html.escape(label, quote=False))))
        else:
            out.append(html.escape(m.group(0), quote=False))
        last = m.end()
    out.append(_bold(html.escape(text[last:], quote=False)))
    return ''.join(out)


def _bold(escaped):
    return _BOLD.sub(lambda m: '<strong>%s</strong>' % m.group(1), escaped)


def render(text):
    """Markdown subset -> HTML (only h3, h4, p, br, ul, ol, li, strong and a; no attributes but href and rel)."""
    lines = (text or '')[:MAX].replace('\r\n', '\n').replace('\r', '\n').split('\n')
    out, para, items, kind = [], [], [], None

    def flush():
        nonlocal para, items, kind
        if para:
            out.append('<p>%s</p>' % '<br>'.join(_inline(l) for l in para))
            para = []
        if items:
            out.append('<%s>%s</%s>' % (kind, ''.join('<li>%s</li>' % _inline(i) for i in items), kind))
            items, kind = [], None

    for raw in lines:
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith('#'):
            flush()
            level = len(line) - len(line.lstrip('#'))
            title = line[level:].strip()
            if title:
                out.append('<%s>%s</%s>' % ('h3' if level <= 2 else 'h4', _inline(title), 'h3' if level <= 2 else 'h4'))
            continue
        ul, ol = _UL.match(line), _OL.match(line)
        if ul or ol:
            k = 'ul' if ul else 'ol'
            if para or (kind and kind != k):
                flush()
            kind = k
            items.append(line[(ul or ol).end():])
            continue
        if items:
            flush()
        para.append(line)
    flush()
    return ''.join(out)


def plain(text, limit=None):
    """The description as plain text (for search snippets): no Markdown marks, one line."""
    t = _LINK.sub(lambda m: m.group(1), text or '')
    t = _BOLD.sub(lambda m: m.group(1), t)
    t = re.sub(r'^\s*(#+|[-*•]|\d{1,3}[.)])\s*', '', t, flags=re.M)
    t = re.sub(r'\s+', ' ', t).strip()
    if limit and len(t) > limit:
        t = t[:limit - 1].rstrip() + '…'
    return t


def lines(text, limit=None):
    """Text with one entry per line (selling points, steps, notes) -> list of non-empty lines."""
    out = [l.strip().lstrip('-*•').strip() for l in (text or '').splitlines()]
    out = [l for l in out if l]
    return out[:limit] if limit else out


_CJK = re.compile('[\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]')


def _join(rows):
    """Lines of one answer -> one paragraph: no space between lines of Chinese or Japanese."""
    out = rows[0] if rows else ''
    for r in rows[1:]:
        out += ('' if _CJK.match(out[-1:]) and _CJK.match(r[:1]) else ' ') + r
    return out


def faq(text, limit=12):
    """Questions and answers: the question on its own line, the answer below it, a blank line between pairs.
    -> [{'q': …, 'a': …}] (answers may span several lines)."""
    out = []
    for block in re.split(r'\n\s*\n', (text or '').replace('\r\n', '\n').strip()):
        rows = [r.strip() for r in block.split('\n') if r.strip()]
        if len(rows) >= 2:
            q = re.sub(r'^(Q|问|問)\s*[:：]\s*', '', rows[0], flags=re.I)
            a = re.sub(r'^(A|答)\s*[:：]\s*', '', _join(rows[1:]), flags=re.I)
            out.append({'q': q, 'a': a})
    return out[:limit]
