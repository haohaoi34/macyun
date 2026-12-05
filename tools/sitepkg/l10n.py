# Localisation engine.
#
# Pages are written once, in Simplified Chinese. Every other language is hand-written in tools/l10n/<lang>.tsv:
#   123 text          a piece of visible text, keyed by the number it has in tools/l10n/master.tsv
#   @name text        a named string: whole sentences with links or highlights, wording used by page scripts, SEO titles
# One line per string: key, one space, text. "\e" is an empty string, "\s" a space at the start or end of a string.
import json, os, re
from .i18n import CODES, HREFLANG, NATIVE

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'l10n')
CJK = re.compile('[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]')
# What the shop for memberships and cards is called (nav, home page band, shop page, footer, account): one of the
# ready-made names in every language, chosen in tools/site.config.json "shop". Templates write <!--k:shop_name-->.
SHOPS = ('store', 'ai', 'claude')
SHOP = json.load(open(os.path.join(os.path.dirname(DIR), 'site.config.json'), encoding='utf-8')).get('shop') or 'store'
if SHOP not in SHOPS:
    raise SystemExit('site.config.json: "shop" must be one of %s, not %r' % (', '.join(SHOPS), SHOP))
NOSPACE = ('zh-CN', 'zh-TW', 'ja')          # languages written without spaces between sentences
PRICE = re.compile(r'\$(\d[\d,]*(?:\.\d\d)?)')   # prices in the Chinese source: $79.90, $1,999
SIZE = re.compile(r'\d{3,4}×\d{3,4}')
TEXT = re.compile(r'>([^<>]+)<')
ATTR = re.compile(r'(placeholder|aria-label)="([^"]+)"')
HEADING_LABEL = re.compile(r'(<span data-heading-label>)([^<]*)(</span>)')
HEADING = re.compile(r'(<(h[1-6]|p(?= data-heading-phrases[\s>]))\b[^>]*>)(.*?)(</\2>)', re.S)
HEADING_PHRASES = re.compile(r'(<(h2|p|span) data-heading-phrases\b[^>]*>)([^<]*)(</\2>)')
PHRASE_STOP = re.compile(r'[。．]\s*(?=\S)|(?<![.\d])\.[ \t]+(?=\S)')
HEADING_STOP = re.compile(r'(?<![.。．])[.。．](?=(?:\s|</[a-z][\w-]*>)*\Z)')
MISSING = {}
API_BASE = json.load(open(os.path.join(os.path.dirname(DIR), 'site.config.json'), encoding='utf-8'))['domain'].rstrip('/') + '/api/v1'
_cache = {}


def _read(path):
    out = {}
    if not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        key, _, text = line.partition(' ')
        text = text.strip(' \t')
        text = '' if text == '\\e' else text
        if text.startswith('\\s'):
            text = ' ' + text[2:]
        if text.endswith('\\s'):
            text = text[:-2] + ' '
        out[key] = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text)
        if key == '@sep':   # separators that are invisible in a text file are written by name
            out[key] = {'nbsp': '\u00a0', 'nnbsp': '\u202f', 'space': ' '}.get(text, text)
    return out


NBSP = '\u00a0'


def _typo(lang, text):
    """Typography that is easy to get wrong by hand: non-breaking spaces before units and, in French, before ; : ? ! and inside « »."""
    if lang in NOSPACE or lang == 'ko':
        return text
    text = re.sub(r'(\d) (GB|TB|Go|To|ГБ|ТБ|%|\$|US\$)(?![\w])', r'\1' + NBSP + r'\2', text)
    text = re.sub(r'(US\$) (\d)', r'\1' + NBSP + r'\2', text)
    if lang == 'fr':
        text = re.sub(r' ([;:?!»])', NBSP + r'\1', text)
        text = text.replace('« ', '«' + NBSP)
    if lang == 'ru':
        text = re.sub(r'(\d) (г\.|дн\.)', r'\1' + NBSP + r'\2', text)
    return text


def master():
    """{normalised Chinese text: id} for every piece of visible text, in tools/l10n/master.tsv."""
    if 'master' not in _cache:
        m = {}
        for name in ('master.tsv', 'master.legal.tsv'):
            for k, v in _read(os.path.join(DIR, name)).items():
                m[v] = k
        _cache['master'] = m
    return _cache['master']


def strings(lang):
    if lang not in _cache:
        d = _read(os.path.join(DIR, lang + '.tsv'))
        d.update(_read(os.path.join(DIR, lang + '.legal.tsv')))
        _cache[lang] = {k: (v if k in ('@sep', '@dec', '@money') else _typo(lang, v)) for k, v in d.items()}
    return _cache[lang]


def has_legal(lang):
    return lang == 'zh-CN' or os.path.exists(os.path.join(DIR, lang + '.legal.tsv'))


def key(lang, name):
    d = strings(lang)
    if '@' + name not in d:
        MISSING.setdefault(lang, set()).add('@' + name)
        return strings('zh-CN').get('@' + name, name)
    return d['@' + name]


def number(lang, value):
    """A number in the language's own format: thousands separator, and two decimals only when there are cents."""
    c = round(float(value) * 100)
    whole = '{:,}'.format(abs(c) // 100).replace(',', key(lang, 'sep'))
    out = whole if c % 100 == 0 else whole + key(lang, 'dec') + '%02d' % (abs(c) % 100)
    return ('-' if c < 0 else '') + out


def money(lang, digits):
    """digits: '79.90' or '1,999' as written in the Chinese source."""
    return key(lang, 'money').replace(' ', NBSP).replace('{n}', number(lang, digits.replace(',', '')))


def norm(text):
    """Chinese text with prices and photo sizes replaced by placeholders, plus the values taken out."""
    prices, sizes = [], []

    def p(m):
        prices.append(m.group(1))
        return '{p%d}' % len(prices)

    def s(m):
        sizes.append(m.group(0))
        return '{size}'
    return SIZE.sub(s, PRICE.sub(p, text)), prices, sizes


def segments(html):
    """Ordered, de-duplicated Chinese text of a page template (text nodes, placeholders and aria-labels)."""
    body = _body(html)[1]
    out, seen = [], set()
    for t in [m.group(1) for m in TEXT.finditer(body)] + [m.group(2) for m in ATTR.finditer(body)]:
        k = norm(t.strip())[0]
        if CJK.search(k) and k not in seen:
            seen.add(k)
            out.append(k)
    return out


def _body(html):
    a = html.index('<x-dc>')
    a = html.index('</helmet>', a) + len('</helmet>')
    b = html.index('</x-dc>')
    return html[:a], html[a:b], html[b:]


def _tr(lang, text):
    core = text.strip()
    if not core or not CJK.search(core):
        return PRICE.sub(lambda p: money(lang, p.group(1)), text)
    k, prices, sizes = norm(core)
    sid = master().get(k)
    d = strings(lang)
    if sid is None or sid not in d:
        MISSING.setdefault(lang, set()).add(sid or ('?' + k))
        return text
    out = d[sid]
    for i, p in enumerate(prices):
        out = out.replace('{p%d}' % (i + 1), money(lang, p))
    for z in sizes:
        out = out.replace('{size}', z, 1)
    lead = text[:len(text) - len(text.lstrip())]
    tail = text[len(text.rstrip()):]
    return lead + out + tail


def _token(lang, name):
    if name == 'sp':
        return '' if lang in NOSPACE else ' '
    if name == 'lang_name':
        return NATIVE[lang]
    if name.startswith('shop_'):
        return key(lang, 'shop.%s.%s' % (SHOP, name[5:]))
    t = key(lang, name)
    t = t.replace('{api_base}', API_BASE)
    t = t.replace('<hi>', '<span style="color: #f5f5f7">').replace('</hi>', '</span>')
    t = t.replace('<mono>', '<span style="font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 15px">').replace('</mono>', '</span>')
    return re.sub(r'<a (\w+)>', r'<a href="\1.dc.html">', t)


JS = '''const L = %s;
    const fmt = (s, o) => String(s).replace(/\\{(\\w+)\\}/g, (m, k) => (k in o ? o[k] : m));
    const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
    const num = (n) => {
      const c = Math.round(n * 100), a = Math.abs(c);
      const w = String(Math.floor(a / 100)).replace(/\\B(?=(\\d{3})+(?!\\d))/g, L.sep);
      return (c < 0 ? '-' : '') + (a %% 100 ? w + L.dec + String(a %% 100).padStart(2, '0') : w);
    };
    const money = (n) => fmt(L.money, { n: num(n) });
    const pl = (s, n) => {
      const f = {};
      String(s).split('|').forEach((x) => { const i = x.indexOf('='); f[x.slice(0, i)] = x.slice(i + 1); });
      let c = 'other';
      try { c = new Intl.PluralRules(L.lang).select(n); } catch (e) {}
      return fmt(f[c] || f.other, { n });
    };'''


def strings_for(lang, prefixes):
    """The strings a page script gets as L (see /*PRE:…*/): the language's money format plus every named string
    under the given prefixes; faq, shopfaq, minifaq and studiofaq become lists of {q, a}."""
    src = strings('zh-CN')
    L = {'lang': HREFLANG[lang], 'money': key(lang, 'money').replace(' ', NBSP), 'sep': key(lang, 'sep'), 'dec': key(lang, 'dec')}
    for prefix in prefixes.split(','):
        if prefix.endswith('faq'):          # faq, shopfaq, minifaq, studiofaq
            n = len([k for k in src if re.match(r'@%s\.\d+\.q$' % prefix, k)])
            L[prefix + 's'] = [{'q': key(lang, '%s.%d.q' % (prefix, i)), 'a': key(lang, '%s.%d.a' % (prefix, i))} for i in range(1, n + 1)]
            continue
        for k in src:
            if k.startswith('@' + prefix + '.'):
                L.setdefault(k[len(prefix) + 2:], key(lang, k[1:]))
        if prefix == 'cards':
            L['eyebrow'] = key(lang, 'shop.%s.name' % SHOP)
    return L


def _preamble(lang, prefixes):
    return JS % json.dumps(strings_for(lang, prefixes), ensure_ascii=False).replace('</', '<\\/')


def localize(html, lang):
    """A page template (Chinese source with tokens) -> the page in one language."""
    head, body, tail = _body(html)
    if lang == 'zh-CN':   # the source language keeps its words; only its prices are formatted
        body = TEXT.sub(lambda m: '>' + PRICE.sub(lambda p: money(lang, p.group(1)), m.group(1)) + '<', body)
    else:
        body = TEXT.sub(lambda m: '>' + _tr(lang, m.group(1)) + '<', body)
        body = ATTR.sub(lambda m: '%s="%s"' % (m.group(1), _tr(lang, m.group(2)).replace('"', '&quot;')), body)
    body = re.sub(r'<!--k:([\w.]+)-->', lambda m: _token(lang, m.group(1)), body)
    from . import biz
    body = biz.fill(body, lang)          # company, contacts, legal venue and time limits from site.config.json
    # Format the translated titles before static rendering and browser-side templating.
    body = HEADING_PHRASES.sub(lambda m: m[1] + PHRASE_STOP.sub(' · ', m[3]) + m[4], body)
    body = HEADING_LABEL.sub(lambda m: m[1] + HEADING_STOP.sub('', m[2]) + m[3], body)
    body = HEADING.sub(lambda m: m[1] + HEADING_STOP.sub('', m[3]) + m[4], body)
    tail = re.sub(r'/\*PRE:([\w,]+)\*/', lambda m: _preamble(lang, m.group(1)), tail)
    head = head.replace('<html lang="zh-CN">', '<html lang="%s">' % HREFLANG[lang], 1)
    return head + body + tail


def update_master(templates, legal=()):
    """Give every new piece of Chinese text the next free number. Numbers already handed out never change."""
    for name, names, prefix in (('master.tsv', [n for n in templates if n not in legal], ''), ('master.legal.tsv', list(legal), 'L')):
        path = os.path.join(DIR, name)
        have = _read(path)
        by_text = {v: k for k, v in have.items()}
        other = set(_read(os.path.join(DIR, 'master.legal.tsv' if not prefix else 'master.tsv')).values()) if prefix else set()
        nxt = max([int(k[len(prefix):]) for k in have] + [0]) + 1
        used = set()
        lines = []
        for page in names:
            first = True
            for seg in segments(templates[page]):
                if seg in used or (prefix and seg in other):
                    continue
                used.add(seg)
                if seg not in by_text:
                    by_text[seg] = prefix + str(nxt)
                    nxt += 1
                if first:
                    lines.append('# ' + page)
                    first = False
                lines.append('%s %s' % (by_text[seg], seg))
        stale = [(k, v) for v, k in by_text.items() if v not in used]
        if stale:   # keep retired numbers in the file so they are never handed out again
            lines.append('# retired')
            lines += ['%s %s' % kv for kv in stale]
        open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    _cache.pop('master', None)
