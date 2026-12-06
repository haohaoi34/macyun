# Checks the built site against the SEO spec: language purity, links, hreflang sets, canonical, h1, titles, noindex, JSON-LD, sitemap.
import argparse, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sitepkg import l10n, i18n, biz
from sitepkg.pages import PAGES
parser = argparse.ArgumentParser()
parser.add_argument('--directory', default=os.path.join(os.path.dirname(HERE), 'dist'))
OUT = parser.parse_args().directory
DOMAIN = json.load(open(os.path.join(HERE, 'site.config.json'), encoding='utf-8'))['domain'].rstrip('/')
pages = {}
for root, _, files in os.walk(OUT):
    for f in files:
        if f == 'index.html':
            rel = '/' + os.path.relpath(root, OUT).replace(os.sep, '/') + '/'
            pages['/' if rel == '/./' else rel] = open(os.path.join(root, f), encoding='utf-8').read()
problems = []
han = re.compile('[　-〿一-鿿＀-￯]')
src = ''.join(l10n._read(os.path.join(l10n.DIR, n)).values() and ''.join(l10n._read(os.path.join(l10n.DIR, n)).values()) for n in ('master.tsv', 'master.legal.tsv', 'zh-CN.tsv'))
def only_cn(lang):
    own = ''.join(l10n.strings(lang).values()) + i18n.NATIVE[lang]
    # the business details filled into the legal pages (the governing law, the court) are written per language in biz.py
    own += ''.join(str(biz.value(lang, k) or '') for k in biz.KEYS)
    return {c for c in src if '一' <= c <= '鿿' and c not in own}
foreign = {'zh-tw': only_cn('zh-TW'), 'ja': only_cn('ja')}
def visible(html):
    body = html[html.index('<body'):]
    body = re.sub(r'<script type="application/json" id="tpl">.*?</script>', '', body, flags=re.S)
    return body
titles, descs = collections.Counter(), collections.Counter()
groups = collections.defaultdict(dict)
index_paths = {p[3] for p in PAGES if p[4]}
for path, html in sorted(pages.items()):
    parts = path.strip('/').split('/', 1)
    lang = parts[0] if parts[0] in [d.strip('/') for d in i18n.DIR.values()] else None
    if not lang:
        continue
    sub = parts[1] + '/' if len(parts) > 1 else ''
    vis = visible(html)
    if lang in foreign:
        bad = sorted({c for c in vis if c in foreign[lang]})
        if bad:
            problems.append('%s: characters that only occur in the Simplified Chinese source: %s' % (path, ''.join(bad)[:40]))
    elif lang != 'zh-cn':
        m = han.search(vis.replace('UU远程', '').replace('向日葵', ''))   # Chinese app names, kept so people can find the apps
        if m:
            v2 = vis.replace('UU远程', '').replace('向日葵', '')
            problems.append('%s: CJK text left: %s' % (path, v2[max(0, m.start() - 30):m.start() + 30].replace('\n', ' ')))
    if len(re.findall(r'<h1[ >]', vis.split('<script')[0])) != 1:
        problems.append('%s: %d h1' % (path, len(re.findall(r'<h1[ >]', vis.split('<script')[0]))))
    canon = re.search(r'<link rel="canonical" href="([^"]+)">', html)
    if '<!--srv:meta-->' in html and not canon:
        continue      # the product page template: the back end writes its title, canonical and links (backend/tests/test_shop_pages.py)
    if not canon or canon.group(1) != DOMAIN + path:
        problems.append('%s: canonical is not self' % path)
    noindex = 'content="noindex, follow"' in html
    if (sub in index_paths or sub.startswith('blog/')) == noindex:      # the blog (sitepkg/blog.py) is indexed throughout
        problems.append('%s: wrong robots setting' % path)
    alts = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', html))
    if not noindex:
        if alts:      # the second and later pages of a blog list have no language versions
            groups[sub][lang] = alts
        t = re.search(r'<title>(.*?)</title>', html).group(1); d = re.search(r'<meta name="description" content="([^"]*)">', html)
        titles[t] += 1; descs[d.group(1) if d else ''] += 1
        if not d or not d.group(1):
            problems.append('%s: no description' % path)
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, flags=re.S):
            try:
                json.loads(block)
            except Exception as e:
                problems.append('%s: JSON-LD does not parse: %s' % (path, e))
    for href in re.findall(r'(?:href|src)="([^"#]+)(?:#[^"]*)?"', html):
        if href.startswith('/') and not href.startswith('//'):
            page_path = href.split('?')[0]                   # Account links may open a tab: /en/account/?tab=orders
            target = page_path if page_path.endswith('/') else None
            if href.startswith('/assets/'):
                if not os.path.exists(os.path.join(OUT, href.split('?')[0].lstrip('/'))):
                    problems.append('%s: missing asset %s' % (path, href))
            elif target not in pages and not os.path.isfile(os.path.join(OUT, page_path.lstrip('/'))):   # files: the blog's feed.xml
                problems.append('%s: broken link %s' % (path, href))
        elif not href.startswith(('http', 'mailto')):
            problems.append('%s: unmapped link %s' % (path, href))
    for sources in re.findall(r'srcset="([^"]+)"', html):
        for entry in sources.split(','):
            image = entry.strip().split()[0]
            if image.startswith('/assets/') and not os.path.isfile(os.path.join(OUT, image.split('?')[0].lstrip('/'))):
                problems.append('%s: missing responsive image %s' % (path, image))
for sub, by_lang in groups.items():
    sets = {json.dumps(sorted(a.items())) for a in by_lang.values()}
    if len(sets) != 1:
        problems.append('hreflang sets differ between languages for /%s' % sub)
    alts = next(iter(by_lang.values()))
    want = {i18n.HREFLANG[c] for c in i18n.CODES if i18n.DIR[c].strip('/') in by_lang} | {'x-default'}
    if set(alts) != want:
        problems.append('hreflang set of /%s is %s, expected %s' % (sub, sorted(alts), sorted(want)))
    for hl, url in alts.items():
        if url.replace(DOMAIN, '') not in pages:
            problems.append('hreflang target missing: %s' % url)
for name, c in (('title', titles), ('description', descs)):
    for text, n in c.items():
        if n > 1:
            problems.append('duplicate %s (%d×): %s' % (name, n, text[:60]))
sm = re.findall(r'<loc>(.*?)</loc>', open(os.path.join(OUT, 'sitemap.xml'), encoding='utf-8').read())
for u in sm:
    p = u.replace(DOMAIN, '')
    if p not in pages or 'noindex' in pages[p]:
        problems.append('sitemap lists a page that is missing or noindex: ' + u)
long_t = [(len(t), t) for t in titles if len(t) > 70]
print('%d pages, %d indexable, %d sitemap URLs, %d page groups with hreflang; %d problems' % (len(pages), sum(titles.values()), len(sm), len(groups), len(problems)))
for p in problems[:40]:
    print('  ', p)
if long_t:
    print('titles over 70 characters:', len(long_t)); [print('  ', n, t) for n, t in sorted(long_t, reverse=True)[:12]]
if problems:
    sys.exit(1)
