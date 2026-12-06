"""The shop's own pages, served with the products already in them so that search engines and visitors without
JavaScript see everything: the landing page /<lang>/cards/ and one page per product /<lang>/cards/<slug>/, each with
its search title and description, links to the same page in the other languages, structured data (Product, offers,
breadcrumbs, questions) and /sitemap-cards.xml.

The pages are the website's own (tools/sitepkg/cards.py, built into dist/): the back end reads the built page,
renders its template (#tpl) with the products (sitetpl, the same rules as the browser script) and fills in the
markers the build left: <!--srv:app--> the page body, <!--srv:data--> the products for the page script (which then
does not ask for them again), <!--srv:meta--> title, description and structured data. dist/_srv/shop.json has each
language's strings. The built pages are read again whenever they change (a new build needs no restart).

Old addresses /<lang>/cards/buy/?p=<slug> move here for good (301)."""
import html
import json
import os
import re
from xml.sax.saxutils import escape as xml_escape

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session as DB

from . import cards, shoptext, sitetpl
from .api.cards import find, for_sale, product_json, related
from .db import get_db

router = APIRouter()
SLUG = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')
CACHE = 'public, max-age=60'


def dist_dir():
    for d in (os.environ.get('SITE_DIST'), os.environ.get('STATIC_DIR'), '/srv/dist',
              os.path.join(os.path.dirname(__file__), '..', '..', 'dist')):
        if d and os.path.isfile(os.path.join(d, '_srv', 'shop.json')):
            return d
    return None


class _Site:
    """dist/_srv/shop.json and the two built shop pages of every language, read again when a file changes."""

    def __init__(self):
        self.files = {}

    def _read(self, path):
        st = os.stat(path)
        hit = self.files.get(path)
        if hit and hit[0] == st.st_mtime_ns:
            return hit[1]
        text = open(path, encoding='utf-8').read()
        self.files[path] = (st.st_mtime_ns, text)
        return text

    def config(self):
        base = dist_dir()
        if base is None:
            return None, None
        path = os.path.join(base, '_srv', 'shop.json')
        hit = self.files.get(path + '#json')
        st = os.stat(path)
        if not hit or hit[0] != st.st_mtime_ns:
            hit = (st.st_mtime_ns, json.loads(self._read(path)))
            self.files[path + '#json'] = hit
        return base, hit[1]

    def page(self, base, rel):
        """A built page, with its markers (see tools/site_build.py document); its template is in shop.json."""
        return self._read(os.path.join(base, rel.lstrip('/')))


SITE = _Site()


def lang_by_dir(cfg, d):
    for code, c in cfg['langs'].items():
        if c['dir'] == d:
            return code
    return None


# ---------- the same values the page scripts compute (tools/web/rt.js shopTile, cards_script.js, cardbuy_script.js) ----------

def _fmt(s, **o):
    return re.sub(r'\{(\w+)\}', lambda m: str(o[m.group(1)]) if m.group(1) in o else m.group(0), str(s))


def money(L, cents):
    a = abs(int(cents))
    w = '{:,}'.format(a // 100).replace(',', L['sep'])
    n = (w + L['dec'] + '%02d' % (a % 100)) if a % 100 else w
    return _fmt(L['money'], n=('-' if cents < 0 else '') + n)


def tile(L, p, href):
    look = {'in': ('#dff3e4', '#0d5c26', L['st_in']), 'pre': ('#ffe9c7', '#7a3d00', L['st_pre']), 'out': ('#e8e8ed', '#6e6e73', L['st_out'])}
    k = look.get(p['state'], look['out'])
    return {'href': href, 'brand': p['brand'], 'name': p['name'], 'region': p.get('region') or '',
            'badge': (p.get('badge') and L.get('badge_' + p['badge'])) or '',
            'from': '' if p.get('from') is None else _fmt(L['from'], p=money(L, p['from'])), 'state': k[2], 'bg': k[0], 'ink': k[1],
            'cta': L['cta_view'] if p['state'] == 'out' else L['cta_buy']}


def faqs(items):
    return [{'q': f['q'], 'a': f['a'], 'id': 'faq-%d' % (i + 1), 'open': 'true' if i == 0 else 'false', 'closed': i != 0,
             'turn': 'rotate(180deg)' if i == 0 else 'none', 'toggle': None} for i, f in enumerate(items)]


def landing_vals(L, products, href):
    """tools/cards_script.js: the products by category, in the back office's order within each."""
    cats = {'membership': [], 'gift_card': [], 'other': []}
    for p in products:
        cats[p.get('category') if p.get('category') in cats else 'other'].append(tile(L, p, href(p['slug'])))
    return {'waiting': False, 'wait': L['loading'], 'emptyLabel': L['empty'], 'categories': cats,
            'show': {k: len(v) > 0 for k, v in cats.items()}, 'allEmpty': not any(cats.values()), 'faqs': faqs(L['shopfaqs'])}


def product_vals(L, j, href):
    return {
        'ready': False, 'waiting': False,           # the options, payment and summary are drawn by the page script
        'showOfferList': True, 'offerList': [
            {'label': s['label'], 'price': money(L, s['price']), 'stock': L['st_' + s['state']]} for s in j['skus']],
        'brand': j['brand'], 'title': j['name'], 'region': j['region'] or '', 'hasRegion': bool(j['region']),
        'intro': j['intro'] or '', 'hasIntro': bool(j['intro']), 'hlLabel': L['hl_label'],
        'highlights': [{'text': t} for t in j['highlights']], 'hasHighlights': bool(j['highlights']),
        'body': j['body_html'] or '', 'hasBody': bool(j['body_html']),
        'howto': [{'n': '%02d' % (i + 1), 'text': t} for i, t in enumerate(j['howto'])], 'hasHowto': bool(j['howto']),
        'notes': [{'text': t} for t in j['notes']], 'hasNotes': bool(j['notes']),
        'faqs': faqs(j['faq']), 'hasFaq': bool(j['faq']),
        'related': [tile(L, q, href(q['slug'])) for q in j['related']], 'hasRelated': bool(j['related']),
        'values': [], 'pays': [], 'sum': {},
    }


# ---------- the page around it ----------

def _json_script(obj):
    return '<script type="application/json" id="page-data">%s</script>' % json.dumps(obj, ensure_ascii=False).replace('<', '\\u003c')


def _ld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False).replace('</', '<\\/')


def assemble(text, app, data, meta):
    a, b = text.index('<!--srv:app-->'), text.index('<!--/srv:app-->')
    out = text[:a] + '\n' + app + '\n' + text[b + len('<!--/srv:app-->'):]
    out = out.replace('<!--srv:data-->', data, 1)
    return out.replace('<!--srv:meta-->', meta, 1)


def _sentence(t, nospace):
    t = (t or '').strip()
    if t and t[-1] not in '。．.!?！？':
        t += '。' if nospace else '.'
    return t


def _cut(t, n):
    if len(t) <= n:
        return t
    t = t[:n - 1]
    if ' ' in t[-30:]:
        t = t[:t.rfind(' ')]
    return t.rstrip(' ,，、;；:：') + '…'


def describe(c, j, t):
    """The search title and description of a product page: the ones written in the back office, else made from the name,
    the intro and the lowest price."""
    title = t['seo_title'] or j['name']
    if c['brand'].lower() not in title.lower():
        title += ' – ' + c['brand']
    if t['seo_desc']:
        return title, t['seo_desc']
    first_offer = min(j['skus'], key=lambda s: (s['state'] == 'out', s['price']))
    offer = ' · '.join((first_offer['label'], money(c['L'], first_offer['price']), c['L']['st_' + first_offer['state']]))
    gap = '' if c['nospace'] else ' '
    limit = 120 if c['nospace'] else 165
    desc = _sentence(j['intro'] or j['name'], c['nospace'])
    if len(desc) + len(gap) + len(offer) <= limit:
        desc += gap + offer
    return title, _cut(desc, limit)


def product_meta(cfg, lang, j, t, localized):
    c = cfg['langs'][lang]
    domain = cfg['domain']
    url = lambda code: '%s/%s/cards/%s/' % (domain, cfg['langs'][code]['dir'], j['slug'])
    available = [code for code in cfg['langs'] if code in localized]
    fallback = available[0] if available else cfg['xdef']
    canonical = next((code for code in shoptext.chain(lang) if code in available), fallback)
    default = next((code for code in shoptext.chain(cfg['xdef']) if code in available), fallback)
    title, desc = describe(c, j, t)
    e = lambda s: html.escape(s, quote=True)
    h = ['<title>%s</title>' % e(title), '<meta name="description" content="%s">' % e(desc), '<link rel="canonical" href="%s">' % url(canonical)]
    h += ['<link rel="alternate" hreflang="%s" href="%s">' % (cfg['langs'][code]['hreflang'], url(code)) for code in available]
    h.append('<link rel="alternate" hreflang="x-default" href="%s">' % url(default))
    h += ['<meta property="og:type" content="website">', '<meta property="og:site_name" content="%s">' % e(cfg['brand']),
          '<meta property="og:title" content="%s">' % e(title), '<meta property="og:description" content="%s">' % e(desc),
          '<meta property="og:url" content="%s">' % url(canonical), '<meta property="og:image" content="%s">' % (cfg.get('og_image_shop') or cfg['og_image']),
          '<meta property="og:locale" content="%s">' % c['og'], '<meta property="og:image:width" content="1200">',
          '<meta property="og:image:height" content="630">', '<meta name="twitter:card" content="summary_large_image">',
          '<meta name="twitter:title" content="%s">' % e(title), '<meta name="twitter:description" content="%s">' % e(desc)]
    h += ['<meta property="og:locale:alternate" content="%s">' % cfg['langs'][code]['og'] for code in available if code != lang]
    availability = {'in': 'InStock', 'pre': 'PreOrder', 'out': 'OutOfStock'}
    seller = {'@type': 'Organization', 'name': cfg['brand']}
    offers = [{'@type': 'Offer', 'name': s['label'], 'sku': str(s['id']), 'priceCurrency': 'USD',
               'price': '%.2f' % (s['price'] / 100), 'availability': 'https://schema.org/' + availability[s['state']],
               'url': url(canonical), 'seller': seller} for s in j['skus']]
    product = {'@context': 'https://schema.org', '@type': 'Product', 'name': j['name'], 'description': desc,
               'brand': {'@type': 'Brand', 'name': j['brand']}, 'sku': j['slug'], 'url': url(canonical),
               'offers': offers}
    crumbs = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': cfg['brand'], 'item': domain + c['home']},
        {'@type': 'ListItem', 'position': 2, 'name': c['shop_name'], 'item': domain + c['cards_path']},
        {'@type': 'ListItem', 'position': 3, 'name': j['name'], 'item': url(lang)}]}
    blocks = [product, crumbs]
    if j['faq']:
        blocks.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in j['faq']]})
    return '\n'.join(h + [_ld(b) for b in blocks])


def landing_meta(cfg, lang, products):
    c = cfg['langs'][lang]
    items = [{'@type': 'ListItem', 'position': i + 1, 'name': p['name'], 'url': '%s%s%s/' % (cfg['domain'], c['cards_path'], p['slug'])}
             for i, p in enumerate(products)]
    return _ld({'@context': 'https://schema.org', '@type': 'ItemList', 'name': c['shop_name'], 'itemListElement': items}) if items else ''


def _html(text, status=200):
    return HTMLResponse(text, status_code=status, headers={'Cache-Control': CACHE if status == 200 else 'no-store'})


def not_found(base, language_dir=''):
    path = os.path.join(base, language_dir, '404.html') if base else None
    if base and not os.path.isfile(path):
        path = os.path.join(base, '404.html')
    text = open(path, encoding='utf-8').read() if path and os.path.isfile(path) else '<!doctype html><title>Not found</title><h1>Not found</h1>'
    return HTMLResponse(text, status_code=404, headers={'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex'})


def _elsewhere(request: Request):
    """Not a language folder (for example /admin/cards/): what the server did before these routes, drop the slash."""
    path = request.url.path
    return RedirectResponse(path.rstrip('/') or '/', status_code=307) if path.endswith('/') and len(path) > 1 else Response(status_code=404)


def unavailable():
    return Response(status_code=503, headers={'Cache-Control': 'no-store', 'Retry-After': '60'})


# ---------- routes ----------

@router.get('/sitemap-cards.xml')
@router.head('/sitemap-cards.xml', include_in_schema=False)
def sitemap(db: DB = Depends(get_db)):
    base, cfg = SITE.config()
    if cfg is None:
        return unavailable()
    urls = [cfg['domain'] + c['cards_path'] for c in cfg['langs'].values()]
    for p in for_sale(db):
        localized = shoptext.product_languages(p)
        for code, c in cfg['langs'].items():
            if code in localized:
                urls.append(cfg['domain'] + c['cards_path'] + p.slug + '/')
    rows = ['  <url><loc>%s</loc></url>' % xml_escape(url) for url in urls]
    body = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % '\n'.join(rows)
    return Response(body, media_type='application/xml', headers={'Cache-Control': 'public, max-age=3600'})


@router.get('/{d}/cards/', response_class=HTMLResponse)
@router.head('/{d}/cards/', include_in_schema=False)
def landing(d: str, request: Request, db: DB = Depends(get_db)):
    base, cfg = SITE.config()
    lang = lang_by_dir(cfg, d) if cfg else None
    if lang is None:
        return _elsewhere(request) if cfg else unavailable()
    c = cfg['langs'][lang]
    text, tpl = SITE.page(base, c['landing']), c['tpl']['landing']
    ps = for_sale(db)
    counts = cards.counts(db, [s.id for p in ps for s in p.skus])
    products = [product_json(db, p, lang, counts) for p in ps]
    href = lambda slug: '%s%s/' % (c['cards_path'], slug)
    app = sitetpl.render(tpl, landing_vals(c['L'], products, href))
    return _html(assemble(text, app, _json_script({'products': products}), landing_meta(cfg, lang, products)))


@router.get('/{d}/cards/buy/')
@router.head('/{d}/cards/buy/', include_in_schema=False)
def old_address(d: str, request: Request, p: str = ''):
    """/cards/buy/?p=<slug> was the product page's address until 2026-12."""
    base, cfg = SITE.config()
    lang = lang_by_dir(cfg, d) if cfg else None
    if lang is None:
        return _elsewhere(request) if cfg else unavailable()
    path = cfg['langs'][lang]['cards_path']
    return RedirectResponse(path + (p + '/' if SLUG.match(p or '') else ''), status_code=301)


@router.get('/{d}/cards/{slug}', include_in_schema=False)
@router.head('/{d}/cards/{slug}', include_in_schema=False)
def add_slash(d: str, slug: str, request: Request):
    base, cfg = SITE.config()
    if cfg is None:
        return unavailable()
    if lang_by_dir(cfg, d) is None:
        return Response(status_code=404)
    q = ('?' + request.url.query) if request.url.query else ''
    return RedirectResponse('/%s/cards/%s/%s' % (d, slug, q), status_code=301)


@router.get('/{d}/cards/{slug}/', response_class=HTMLResponse)
@router.head('/{d}/cards/{slug}/', include_in_schema=False)
def product_page(d: str, slug: str, request: Request, db: DB = Depends(get_db)):
    base, cfg = SITE.config()
    lang = lang_by_dir(cfg, d) if cfg else None
    if lang is None:
        return _elsewhere(request) if cfg else unavailable()
    if slug == 'order':          # the order page stays a static page (in production the web server sends it before this)
        f = os.path.join(base, d, 'cards', 'order', 'index.html')
        return FileResponse(f, headers={'Cache-Control': CACHE}) if os.path.isfile(f) else not_found(base, d)
    p = find(db, slug) if SLUG.match(slug) else None
    if p is None:
        return not_found(base, d)
    c = cfg['langs'][lang]
    text, tpl = SITE.page(base, c['product']), c['tpl']['product']
    j = product_json(db, p, lang, cards.counts(db, [s.id for s in p.skus]), full=True)
    j['related'] = related(db, p, lang)
    href = lambda s: '%s%s/' % (c['cards_path'], s)
    app = sitetpl.render(tpl, product_vals(c['L'], j, href))
    out = assemble(text, app, _json_script({'product': j}), product_meta(cfg, lang, j, shoptext.content(p, lang), shoptext.product_languages(p)))
    return _html(out.replace('/choose-language/#cards/buy/', '/choose-language/#cards/%s/' % p.slug))   # language links keep the product
