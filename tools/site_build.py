# Builds the deployable multilingual site from the same templates as the design canvas.
#   python3 site_build.py            -> ../dist     (production: absolute links, canonical URLs on the configured domain)
#   python3 site_build.py --preview  -> ../preview  (same pages with relative links, opens from any folder or static host)
# What it implements from the "多语言与 SEO 规范" document: one URL per language, self canonical, hreflang sets with x-default,
# titles and descriptions per language, JSON-LD (Organization, Product, Service, BreadcrumbList), noindex on account pages,
# sitemap.xml, robots.txt, root redirect, a language chooser and a non-forcing language suggestion bar.
import argparse, base64, datetime, hashlib, html as H, json, os, posixpath, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sitepkg import biz, blog, common, i18n, l10n, prices
from sitepkg.pages import PAGES, LEGAL, PATH, templates

CFG = json.load(open(os.path.join(HERE, 'site.config.json'), encoding='utf-8'))
DOMAIN = CFG['domain'].rstrip('/')
parser = argparse.ArgumentParser()
parser.add_argument('--preview', action='store_true')
parser.add_argument('--output', help='Build into a new directory, leaving the live site untouched.')
parser.add_argument('--state', help='What the last published build looked like (page fingerprints and their dates), for '
                    'the sitemap dates and the list of changed pages. Default: tools/.build-state.json')
args = parser.parse_args()
REL = args.preview
OUT = os.path.abspath(args.output or os.path.join(os.path.dirname(HERE), 'preview' if REL else 'dist'))
LANGS = [c for c in i18n.CODES if c == 'zh-CN' or os.path.exists(os.path.join(l10n.DIR, c + '.tsv'))]
DIRS = {c: i18n.DIR[c].strip('/') for c in LANGS}
XDEF = CFG['x_default']
META = {p[0]: (p[4], p[5]) for p in PAGES}          # name -> (indexable, key)
GALLERY_PAGES = {'Order', 'OrderStudio'}
GALLERY_FILES = ('configurator-gallery.css', 'configurator-gallery.js')
ICON_DIR = os.path.join(HERE, 'web', 'icons')
VERIFY_DIR = os.path.join(HERE, 'web', 'verify')     # search engine ownership files (Baidu, Google, Yandex, Bing), copied to the root
STATE = args.state or os.path.join(HERE, '.build-state.json')
BRAND_MARK = 'brand-mark.png'
try:      # the articles under content/blog (sitepkg/blog.py); the preview also shows drafts and articles dated ahead
    BLOG = blog.Blog(preview=REL)
except blog.BlogError as err:
    raise SystemExit(str(err))
BLOG_LANGS = [c for c in BLOG.langs() if c in LANGS]
BLOG_LINK = re.compile(r'<a href="@@BLOG_HREF@@" data-blog-link>.*?</a>')


def exists(lang, name):
    return name not in LEGAL or l10n.has_legal(lang)


def path_of(lang, name):
    """Site path of a page; a page that has no version in this language falls back to the default language."""
    if name == 'Language':
        return '/choose-language/'
    if not exists(lang, name):
        lang = XDEF
    return '/%s/%s' % (DIRS[lang], PATH[name])


def link(target, cur, frag=''):
    if not REL:
        return target + frag
    rel = posixpath.relpath(target, cur)
    return ('' if rel == '.' else rel + '/') + 'index.html' + frag


def site_js():
    banner = {DIRS[c]: {'lang': i18n.HREFLANG[c], 'msg': l10n.key(c, 'banner'), 'yes': l10n.key(c, 'banner_yes'), 'no': l10n.key(c, 'banner_no'),
                        'routes': [p[3] for p in PAGES if exists(c, p[0])] + BLOG.routes(c)} for c in LANGS}
    rt = open(os.path.join(HERE, 'web', 'rt.js'), encoding='utf-8').read()
    bn = open(os.path.join(HERE, 'web', 'banner.js'), encoding='utf-8').read().replace('/*BANNER*/{}', json.dumps(banner, ensure_ascii=False))
    nv = open(os.path.join(HERE, 'web', 'nav.js'), encoding='utf-8').read()
    return rt + '\n' + bn + '\n' + nv


def site_css():
    return common.CSS + EXTRA_CSS + blog.CSS


# Bundles use immutable filenames in production. Other assets keep query-string versions.
SITE_BUNDLES = {}
VERSION = {}


def asset(name, cur):
    filename = name if REL else SITE_BUNDLES.get(name, name)
    path = url_of('/assets/' + filename, cur)
    return path + ('?v=' + VERSION[name] if name in VERSION else '')


def build_brand_marks():
    from PIL import Image
    target = os.path.join(OUT, 'assets')
    os.makedirs(target, exist_ok=True)
    with Image.open(os.path.join(ICON_DIR, BRAND_MARK)) as source:
        for width in (30, 60):
            name = 'brand-mark-%d.png' % width
            path = os.path.join(target, name)
            source.convert('RGBA').resize((width, width), Image.LANCZOS).save(path, optimize=True)
            with open(path, 'rb') as image:
                VERSION[name] = hashlib.sha256(image.read()).hexdigest()[:10]


def brand_image(tpl, cur):
    srcset = '%s 2x, %s 3.2x' % (asset('brand-mark-60.png', cur), asset(BRAND_MARK, cur))
    return tpl.replace('@@BRAND_MARK@@', asset('brand-mark-30.png', cur)).replace('@@BRAND_SRCSET@@', srcset)


def map_links(text, lang, cur):
    def one(m):
        name = m.group(1)
        frag = ('#' + cur.split('/', 2)[2]) if name == 'Language' else ''
        return link(path_of(lang, name), cur, frag)
    return re.sub(r'(\w+)\.dc\.html', one, text)


# Photographs. A file in tools/photos named after a slot (home-mac-mini.jpg, mac-mini-hero.jpg, configure-mac-studio.png …,
# see photos/README.md) is cropped to the slot's shape, resized for phones and large screens, saved as WebP with a JPEG fallback,
# and put in place of the slot. A slot without a photograph gets a quiet panel with a line drawing, never the shooting note.
PHOTO_DIR = os.path.join(HERE, 'photos')
PHOTO_URLS = {}      # slot -> URL of the largest JPEG, for structured data
_photo_cache = {}
GLYPH = {'home-mac-mini': 'box', 'mac-mini-hero': 'box', 'home-mac-studio': 'tower', 'mac-studio-hero': 'tower',
         'home-datacenter': 'rack', 'hosting-hero': 'rack', 'configure-mac-mini': 'box', 'configure-mac-studio': 'tower'}
PANEL = {'white': ('linear-gradient(160deg, #ffffff 0%, #ececf0 100%)', '#86868b'),
         'light': ('linear-gradient(160deg, #f5f5f7 0%, #e3e3e8 100%)', '#86868b'),
         'dark': ('linear-gradient(160deg, #2c2c2e 0%, #161617 100%)', '#6e6e73')}
PHOTO_CREDITS_PATH = os.path.join(PHOTO_DIR, 'credits.json')
PHOTO_CREDITS = {}
if os.path.exists(PHOTO_CREDITS_PATH):
    with open(PHOTO_CREDITS_PATH, encoding='utf-8') as photo_credits_file:
        PHOTO_CREDITS = json.load(photo_credits_file)


def photo_source(slot):
    for ext in ('jpg', 'jpeg', 'png', 'webp'):
        p = os.path.join(PHOTO_DIR, '%s.%s' % (slot, ext))
        if os.path.exists(p):
            return p
    return None


def photo_files(slot, size):
    """[(width, webp path, jpeg path)] under /assets/photos for one slot, written once per build."""
    key = (slot, size)
    if key in _photo_cache:
        return _photo_cache[key]
    src_path = photo_source(slot)
    files = None
    if src_path:
        from PIL import Image, ImageOps
        w, h = (int(x) for x in size.split('×'))
        digest = hashlib.sha256(open(src_path, 'rb').read() + (size + '|responsive-v2').encode()).hexdigest()[:10]
        img = ImageOps.exif_transpose(Image.open(src_path)).convert('RGB')
        files = []
        max_width = min(w, img.width)
        # A full-width photo in the 1080px wrapper has 1036 CSS pixels after its side padding.
        widths = [n for n in (360, 480, 720, 960, 1036, 1200, 1600, 2000, 2072) if n < max_width]
        for width in widths + [max_width]:
            out = ImageOps.fit(img, (width, round(width * h / w)), Image.LANCZOS)
            base = '/assets/photos/%s-%s-%d' % (slot, digest, width)
            os.makedirs(os.path.join(OUT, 'assets', 'photos'), exist_ok=True)
            out.save(os.path.join(OUT, base.lstrip('/') + '.webp'), 'WEBP', quality=80, method=6)
            out.save(os.path.join(OUT, base.lstrip('/') + '.jpg'), 'JPEG', quality=82, optimize=True, progressive=True)
            files.append((width, base + '.webp', base + '.jpg'))
        PHOTO_URLS[slot] = files[-1][2]
    _photo_cache[key] = files
    return files


def url_of(path, cur):
    return posixpath.relpath(path, cur) if REL else path


def picture(slot, size, alt, cur, radius, cls='', eager=False):
    files = photo_files(slot, size)
    if not files:
        return None
    w, h = (int(x) for x in size.split('×'))
    srcset = lambda i: ', '.join('%s %dw' % (url_of(f[i], cur), f[0]) for f in files)
    sizes = '(max-width: 1080px) calc(100vw - 44px), 1036px'
    return ('<picture%s><source type="image/webp" srcset="%s" sizes="%s">'
            '<img src="%s" srcset="%s" sizes="%s" alt="%s" width="%d" height="%d"%s decoding="async" '
            'style="display: block; width: 100%%; height: auto; border-radius: %dpx"></picture>') % (
        (' class="%s"' % cls) if cls else '', srcset(1), sizes, url_of(files[0][2], cur), srcset(2), sizes, alt, w, h,
        ' fetchpriority="high"' if eager else ' loading="lazy"', radius)


def glyph(name, color, cls=''):
    return '<span%s aria-hidden="true">%s</span>' % ((' class="%s"' % cls) if cls else '', common.icon(name, 120, color, '0.8'))


def credit_line(credit, lang):
    return '<a href="%s">%s</a> · %s · <a href="%s">%s</a> · %s' % (
        H.escape(credit['source']), H.escape(credit['title']), H.escape(credit['author']),
        H.escape(credit['license_url']), H.escape(credit['license']), H.escape(l10n.key(lang, 'photo_crop')))


def photos(tpl, cur, lang):
    def box(m):
        attrs, inner = m.group(1), m.group(2)
        slot, size, tone = (re.search(r'data-%s="([^"]*)"' % a, attrs).group(1) for a in ('photo', 'size', 'tone'))
        alt = re.search(r'aria-label="([^"]*)"', attrs).group(1)
        style = re.search(r'style="([^"]*)"', attrs).group(1)
        height = int(re.search(r'height: (\d+)px', style).group(1))
        radius = int(re.search(r'border-radius: (\d+)px', style).group(1))
        pic = picture(slot, size, alt, cur, radius, eager=slot.endswith('-hero') or slot == 'home-mac-mini')
        if pic:
            credit = PHOTO_CREDITS.get(slot)
            if credit and not credit.get('page') and os.path.basename(photo_source(slot)) == credit['filename']:
                caption = '<span aria-hidden="true">%s · </span>%s' % (alt, credit_line(credit, lang))
                return (
                    '<figure style="margin: 0">%s'
                    '<figcaption style="margin-top: 10px; color: #6e6e73; font-size: 12px; line-height: 1.5">'
                    '%s</figcaption></figure>'
                ) % (pic, caption)
            return pic
        bg, ink = PANEL[tone]
        return ('<div class="ph ph-box" aria-hidden="true" style="height: %dpx; border-radius: %dpx; background: %s; '
                'display: flex; align-items: center; justify-content: center">%s</div>') % (height, radius, bg, glyph(GLYPH.get(slot, 'box'), ink))

    def stage(m):
        attrs = m.group(1)
        product = re.search(r'data-product="([^"]*)"', attrs).group(1)
        style = re.search(r'style="([^"]*)"', attrs).group(1)
        parts = []
        for slot, cls in (('configure-mac-mini', 'for-mini'), ('configure-mac-studio', 'for-studio')):
            parts.append(picture(slot, '1600×1400', 'Mac mini' if cls == 'for-mini' else 'Mac Studio', cur, 28, cls)
                         or glyph(GLYPH[slot], '#86868b', cls))
        style = re.sub(r'border: 1px dashed [^;]+; ', '', style).replace('background: #f5f5f7', 'background: ' + PANEL['light'][0])
        if all(p.startswith('<picture') for p in parts):
            style = 'border-radius: 28px; overflow: hidden'
        return '<div class="ph ph-stage" data-product="%s" style="%s">%s</div>' % (product, style, ''.join(parts))

    def footer_credit(m):
        slot = m.group(1)
        credit = PHOTO_CREDITS.get(slot, {})
        source = photo_source(slot)
        if not (credit.get('page') and source and os.path.basename(source) == credit['filename']):
            return ''
        return ' · <a href="%s" style="text-decoration: underline">%s</a>' % (
            H.escape(url_of(credit['page'], cur)), H.escape(l10n.key(lang, 'photo_credit')))

    tpl = re.sub(r'<!--photo-credit:([a-z0-9-]+)-->', footer_credit, tpl)
    tpl = re.sub(r'<div (class="ph ph-box"[^>]*)>(.*?)</div>', box, tpl, flags=re.S)
    return re.sub(r'<div (class="ph ph-stage"[^>]*)>(.*?)</div>', stage, tpl, flags=re.S)



def share_image(path, line='Mac mini  ·  Mac Studio', fonts=None):
    """The picture shown when a page is shared (og:image), 1200×630: the site icon, the name and a line under it (the two
    machines; the shop pages use web/icons/og-claude.png, made with line='Claude Pro  ·  Max  ·  Ultra') on a quiet gradient."""
    from PIL import Image, ImageDraw, ImageFont

    def font(names, size):
        for n in names:
            try:
                return ImageFont.truetype(n, size)
            except OSError:
                pass
        return ImageFont.load_default(size=size)
    big = font((fonts or {}).get('big', []) + ['InterDisplay-SemiBold.otf', '/System/Library/Fonts/SFNS.ttf', 'HelveticaNeue.ttc', 'arialbd.ttf', 'DejaVuSans-Bold.ttf'], 124)
    small = font((fonts or {}).get('small', []) + ['Inter-Regular.otf', '/System/Library/Fonts/SFNS.ttf', 'HelveticaNeue.ttc', 'arial.ttf', 'DejaVuSans.ttf'], 42)
    S = 2                                                # drawn at twice the size, then reduced, for smooth edges
    img = Image.new('RGB', (1200 * S, 630 * S), '#ffffff')
    d = ImageDraw.Draw(img)
    for y in range(630 * S):                             # white to #ececf0, top to bottom
        t = y / (630 * S - 1)
        d.line([(0, y), (1200 * S, y)], fill=(round(255 - 19 * t), round(255 - 19 * t), round(255 - 15 * t)))
    icon = os.path.join(HERE, 'web', 'icons', 'icon-512.png')
    if os.path.exists(icon):
        mark = Image.open(icon).convert('RGBA').resize((112 * S, 112 * S), Image.LANCZOS)
        img.paste(mark, ((1200 * S - 112 * S) // 2, 128 * S), mark)
    img = img.resize((1200, 630), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    d.text((600, 338), CFG['brand'], font=big, fill='#1d1d1f', anchor='mm')
    d.text((600, 446), line, font=small, fill='#6e6e73', anchor='mm')
    img.save(path, optimize=True)


def split(dc):
    """A design component file -> (template, page script, default props)."""
    _, body, tail = l10n._body(dc)
    m = re.search(r"data-dc-script data-props='([^']*)'>\n(.*)</script>", tail, flags=re.S)
    props = {k: v.get('default') for k, v in json.loads(m.group(1)).items() if not k.startswith('$')}
    return body.strip(), m.group(2), props


EXTRA_CSS = '''
html{-webkit-text-size-adjust:100%}
img{max-width:100%;height:auto}
html:lang(zh-Hant) body{font-family:"SF Pro TC","PingFang TC",-apple-system,BlinkMacSystemFont,"Helvetica Neue","Microsoft JhengHei",Arial,sans-serif}
html:lang(ja) body{font-family:"SF Pro JP","Hiragino Sans","Hiragino Kaku Gothic ProN",-apple-system,BlinkMacSystemFont,"Yu Gothic UI","Meiryo","Helvetica Neue",Arial,sans-serif;line-break:strict}
html:lang(ko) body{font-family:"SF Pro KR","Apple SD Gothic Neo",-apple-system,BlinkMacSystemFont,"Malgun Gothic","Helvetica Neue",Arial,sans-serif;word-break:keep-all}
html:lang(en) body,html:lang(es) body,html:lang(fr) body,html:lang(de) body,html:lang(pt) body,html:lang(ru) body{font-family:"SF Pro Text",-apple-system,BlinkMacSystemFont,"Helvetica Neue","Segoe UI",Roboto,Arial,sans-serif}
html:lang(de) h1,html:lang(de) h2,html:lang(ru) h1,html:lang(ru) h2{-webkit-hyphens:auto;hyphens:auto;overflow-wrap:break-word}
.prose{font-size:17px;line-height:1.53;color:#1d1d1f;overflow-wrap:break-word}
.prose>:first-child{margin-top:0!important}
.prose h3{margin:44px 0 0;font-size:24px;font-weight:600;line-height:1.17;letter-spacing:-.005em}
.prose h4{margin:30px 0 0;font-size:19px;font-weight:600;line-height:1.21}
.prose p{margin:14px 0 0}
.prose ul,.prose ol{margin:14px 0 0;padding-left:1.4em}
.prose ul{list-style:disc}.prose ol{list-style:decimal}
.prose li{margin:8px 0 0;padding-left:.2em}
.prose li::marker{color:#86868b}
.prose strong{font-weight:600}
.prose a{color:#0066cc}
@media(max-width:600px){section[style*="padding: 104px 0"],section[style*="padding: 128px 0"]{padding-top:64px!important;padding-bottom:64px!important}}
@media(max-width:600px){.cfg-price{text-align:left!important}
[style*="border-radius: 18px; padding: 32px"]{padding:22px!important}
[style*="border-radius: 12px; padding: 8px 24px"]{padding:6px 16px!important}
[style*="border-radius: 12px; padding: 24px"]{padding:18px 16px!important}
[style*="border-radius: 28px; padding: 44px 40px"],[style*="border-radius: 28px; padding: 40px 40px 44px"]{padding:32px 26px!important}}
'''


def first(pattern, text, default=''):
    m = re.search(pattern, text, flags=re.S)
    return re.sub(r'<[^>]+>', '', m.group(1)).strip() if m else default


def crumbs(body, cur):
    m = re.search(r'<ol aria-label="[^"]*"[^>]*>(.*?)</ol>', body, flags=re.S)
    if not m:
        return None
    items = []
    for li in re.findall(r'<li(?! aria-hidden)[^>]*>(.*?)</li>', m.group(1), flags=re.S):
        a = re.search(r'<a href="([^"]+)"', li)
        url = cur
        if a:
            url = a.group(1) if a.group(1).startswith('/') else posixpath.normpath(posixpath.join(cur, a.group(1).replace('index.html', ''))) + '/'
        items.append((re.sub(r'<[^>]+>', '', li).strip(), DOMAIN + url))
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(items)]}


def structured(lang, name, cur, desc, body):
    out = []
    org = {'@type': 'Organization', '@id': DOMAIN + '/#organization', 'name': CFG['brand']}
    if name == 'Main':
        o = {'@context': 'https://schema.org', **org, 'url': DOMAIN + '/', 'description': desc}
        o['logo'] = DOMAIN + (CFG.get('logo') or '/assets/icon-512.png')
        email = biz.config().get('support_email') or CFG.get('support_email')
        if email:
            o['contactPoint'] = {'@type': 'ContactPoint', 'contactType': 'customer support', 'email': email,
                                 'availableLanguage': [i18n.HREFLANG[c] for c in LANGS]}
        out.append(o)
        out.append({'@context': 'https://schema.org', '@type': 'WebSite', '@id': DOMAIN + '/#website',
                    'name': CFG['brand'], 'url': DOMAIN + '/', 'inLanguage': [i18n.HREFLANG[c] for c in LANGS], 'publisher': org})
    if name in ('MacMini', 'MacStudio', 'Hosting'):
        service = {'@context': 'https://schema.org', '@type': 'Service', '@id': DOMAIN + cur + '#service',
                   'name': first(r'<h1[^>]*>\s*<span[^>]*>(.*?)</span>', body), 'description': desc,
                   'provider': org, 'url': DOMAIN + cur}
        key = {'MacMini': 'mini', 'MacStudio': 'studio', 'Hosting': 'hosting'}[name]
        slot = {'mini': 'mac-mini-hero', 'studio': 'mac-studio-hero', 'hosting': 'hosting-hero'}[key]
        images = CFG.get('images', {}).get(key) or ([PHOTO_URLS[slot]] if slot in PHOTO_URLS else [])
        if images:
            service['image'] = [DOMAIN + url for url in images]
        out.append(service)
    if name in ('UseClaude', 'UseIOS', 'UseAuto'):
        out.append({'@context': 'https://schema.org', '@type': 'Service', 'name': first(r'<h1[^>]*>\s*<span[^>]*>(.*?)</span>', body),
                    'description': desc, 'provider': org, 'url': DOMAIN + cur})
    if name == 'About':
        o = {'@type': 'Organization', 'name': CFG['brand'], 'url': DOMAIN + path_of(lang, 'Main'),
             'logo': DOMAIN + (CFG.get('logo') or '/assets/icon-512.png')}
        if biz.config().get('company_name'):
            o['legalName'] = biz.config()['company_name_latin' if lang not in ('zh-CN', 'zh-TW', 'ja') else 'company_name'] or biz.config()['company_name']
        email = biz.config().get('support_email') or CFG.get('support_email')
        if email:
            o['email'] = email
            o['contactPoint'] = {'@type': 'ContactPoint', 'contactType': 'customer support', 'email': email,
                                 'availableLanguage': [i18n.HREFLANG[c] for c in LANGS]}
        out.append({'@context': 'https://schema.org', '@type': 'AboutPage', 'name': first(r'<h1[^>]*>\s*<span[^>]*>(.*?)</span>', body),
                    'description': desc, 'url': DOMAIN + cur, 'inLanguage': i18n.HREFLANG[lang], 'mainEntity': o})
    if name in FAQS:      # the page's questions, as shown on it (Bing and Yandex use them; Google keeps FAQ results for a few sites)
        qa = l10n.strings_for(lang, FAQS[name])[FAQS[name] + 's']
        out.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'inLanguage': i18n.HREFLANG[lang],
                    'mainEntity': [{'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': re.sub(r'<[^>]+>', '', f['a'])}}
                                   for f in qa]})
    if name != 'Main':
        c = crumbs(body, cur)
        if c:
            out.append(c)
    return out


# page -> its questions' prefix. Not the shop's landing page: its product pages carry their own FAQPage (shop_pages.py)
FAQS = {'MacMini': 'minifaq', 'MacStudio': 'studiofaq', 'Support': 'faq', 'Compare': 'cmpfaq', 'Providers': 'prvfaq',
        'UseClaude': 'ccfaq', 'UseIOS': 'iosfaq', 'UseAuto': 'autofaq', 'Pricing': 'pricefaq', 'Security': 'secfaq'}


def content_language(lang):
    """zh-CN, zh-TW, en-US, ja-JP …: the language and region of the page, from its Open Graph locale."""
    return i18n.OG[lang].replace('_', '-')


def og_image(name):
    """The shared picture of a page: the shop pages have their own (the Claude plans), the rest the site's."""
    if name in ('Cards', 'CardBuy') and os.path.exists(os.path.join(ICON_DIR, 'og-claude.png')):
        return '/assets/og-claude.png'
    return CFG['og_image']


def head(lang, name, cur, body):
    index, key = META[name]
    index = index and exists(lang, name)
    key = 'shop_' + l10n.SHOP if key == 'cards' else key      # the shop page's title follows the shop's name
    title = l10n.key(lang, ('meta.%s.title' if index else 'title.%s') % key) if (index or name not in LEGAL) else ''
    desc = l10n.key(lang, 'meta.%s.desc' % key) if index else ''
    e = lambda t: H.escape(t, quote=True)
    h = ['<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">', '<title>%s</title>' % e(title),
         # Declare the locale and responsive layout alongside the alternate URLs.
         '<meta http-equiv="content-language" content="%s">' % content_language(lang),
         '<meta name="applicable-device" content="pc,mobile">', '<meta http-equiv="Cache-Control" content="no-transform">',
         '<meta name="theme-color" content="#ffffff">', '<meta name="format-detection" content="telephone=no">',
         icon_links(cur), '<link rel="manifest" href="%s">' % asset('site.webmanifest', cur)]
    if desc:
        h.append('<meta name="description" content="%s">' % e(desc))
    # Use only the configured language's keyword list. The title and visible copy describe the actual offer.
    kw = l10n.strings(lang).get('@meta.%s.kw' % key) if index else None
    if kw:
        h.append('<meta name="keywords" content="%s">' % e(kw))
    h.append('<link rel="canonical" href="%s">' % (DOMAIN + cur))
    if index:
        for c in LANGS:
            if exists(c, name):
                h.append('<link rel="alternate" hreflang="%s" href="%s">' % (i18n.HREFLANG[c], DOMAIN + path_of(c, name)))
        h.append('<link rel="alternate" hreflang="x-default" href="%s">' % (DOMAIN + path_of(XDEF, name)))
        h += ['<meta property="og:type" content="website">', '<meta property="og:site_name" content="%s">' % e(CFG['brand']),
              '<meta property="og:title" content="%s">' % e(title), '<meta property="og:description" content="%s">' % e(desc),
              '<meta property="og:url" content="%s">' % (DOMAIN + cur), '<meta property="og:image" content="%s">' % (DOMAIN + og_image(name)),
              '<meta property="og:locale" content="%s">' % i18n.OG[lang],
              '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
              '<meta name="twitter:card" content="summary_large_image">', '<meta name="twitter:title" content="%s">' % e(title),
              '<meta name="twitter:description" content="%s">' % e(desc)]
        h += ['<meta property="og:locale:alternate" content="%s">' % i18n.OG[c] for c in LANGS if c != lang and exists(c, name)]
    else:
        h.append('<meta name="robots" content="noindex, follow">')
    h.append('<script>%s</script>' % HEADJS)
    h.append('<link rel="stylesheet" href="%s">' % asset('site.css', cur))
    if name in GALLERY_PAGES:
        h.append('<link rel="stylesheet" href="%s">' % asset(GALLERY_FILES[0], cur))
    for block in (structured(lang, name, cur, desc, body) if index else []):
        h.append('<script type="application/ld+json">%s</script>' % json.dumps(block, ensure_ascii=False).replace('</', '<\\/'))
    return '\n'.join(h)


def icon_links(cur):
    return '<link rel="icon" href="%s" sizes="16x16 32x32 48x48" type="image/x-icon">\n<link rel="apple-touch-icon" href="%s">' % (
        asset('favicon.ico', cur), asset('apple-touch-icon.png', cur))


# Runs before the stylesheet paints the header: a visitor who is signed in sees the account menu, not "Sign in".
HEADJS = "try{if(localStorage.getItem('mb_in')==='1')document.documentElement.classList.add('mb-in')}catch(e){}"

TURNSTILE = 'https://challenges.cloudflare.com'
CAPTCHA_PAGES = ('Login', 'Register', 'HostingApply', 'Order', 'OrderStudio', 'CardBuy')   # forms with the Cloudflare Turnstile bot check (when it is on); the last three for buying without an account


def csp(inline_scripts, captcha=False, analytics=False):
    """Pin inline scripts by hash and allow Cloudflare services only on pages that use them."""
    hashes = ' '.join("'sha256-%s'" % base64.b64encode(hashlib.sha256(x.encode('utf-8')).digest()).decode() for x in inline_scripts)
    cf = (' ' + TURNSTILE) if captcha else ''
    frame = ("; frame-src %s" % TURNSTILE) if captcha else ''
    # Cloudflare injects its beacon at the edge, with either a fixed or a versioned script URL.
    beacon = 'https://static.cloudflareinsights.com/beacon.min.js'
    script_sources = (f' {beacon} {beacon}/' if analytics else '') + cf
    rum = ' https://cloudflareinsights.com/cdn-cgi/rum' if analytics else ''
    return ('<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\'%s%s; style-src \'self\' \'unsafe-inline\'; '
            'img-src \'self\' data:; connect-src \'self\'%s; font-src \'self\'%s; object-src \'none\'; base-uri \'self\'; form-action \'self\'">' % (
                (' ' + hashes) if hashes else '', script_sources, rum, frame))


PRICE_PAGES = ('Main', 'MacMini', 'MacStudio', 'Hosting')


def baked_prices(lang):
    """The amounts a static page was built with and how this language writes money (site.js rewrites changed ones)."""
    d = prices.script_data()
    items = {}
    for m in d['mac']:
        for c in m['chips']:
            items['c:%s|%s' % (m['model'], c['chip'])] = c['base']
        items['m:' + m['model']] = prices.model_from(m['model'])
    for k in ('Mac mini', 'Mac Studio', 'desktop'):
        items['h:' + k] = prices.hosting(k)
    f = {'money': l10n.key(lang, 'money').replace(' ', l10n.NBSP), 'sep': l10n.key(lang, 'sep'), 'dec': l10n.key(lang, 'dec'), 'items': items}
    return '<script type="application/json" id="baked-prices">%s</script>' % json.dumps(f, ensure_ascii=False).replace('<', '\\u003c')


def document(lang, name, cur, body, tpl, script, props, dynamic):
    have = ' '.join(DIRS[c] for c in LANGS if exists(c, name))
    tail = ['<script src="%s" defer></script>' % asset('site.js', cur)]
    if name in PRICE_PAGES and not REL:
        tail.insert(0, baked_prices(lang))
    inline = [HEADJS]
    fallback = ''
    if dynamic:
        page_js = '(function () {\nvar DCLogic = MacyunRT.DCLogic;\n%s\nMacyunRT.mount(Component, %s, %s, document.getElementById("app"));\ndocument.documentElement.classList.add("mb-page-ready");\n})();' % (
            script, json.dumps(props, ensure_ascii=False), json.dumps(tpl, ensure_ascii=False))
        digest = hashlib.sha256(page_js.encode('utf-8')).hexdigest()[:10]
        route_script = 'page.%s.%s.%s.js' % (DIRS[lang], name.lower(), digest)
        write('/assets/' + route_script, page_js, newline='\n')
        tail.append('<script src="%s" defer></script>' % asset(route_script, cur))
        code = '''(function () {
  function showFallback() {
    if (!document.documentElement.classList.contains('mb-page-ready')) document.getElementById('script-fallback').hidden = false;
  }
  document.addEventListener('DOMContentLoaded', showFallback);
  setTimeout(showFallback, 8000);
})();'''
        inline.append(code)
        tail.append('<script>%s</script>' % code)
        msg = '<p style="%s; padding-block: 12px"><a href="%s">%s</a></p>' % (
            common.W, link(path_of(lang, 'Support'), cur), H.escape(l10n.key(lang, 'ui.script_unavailable')))
        fallback = '<div id="script-fallback" hidden role="status">%s</div><noscript>%s</noscript>\n' % (msg, msg)
    if name in GALLERY_PAGES:
        tail.append('<script src="%s" defer></script>' % asset(GALLERY_FILES[1], cur))
    hd = head(lang, name, cur, body)
    if not REL:
        policy = csp(inline, captcha=name in CAPTCHA_PAGES, analytics=META[name][0] and name not in CAPTCHA_PAGES)
        hd = hd.replace('<meta name="viewport"', policy + '\n<meta name="viewport"', 1)
    skip = '<a class="skip-content" href="#main">%s</a>\n' % H.escape(l10n.key(lang, 'ui.skip_content'))
    app = '<div id="app">\n%s\n</div>' % body
    if name in SERVED and not REL:
        # The live site serves these two pages from the back end (backend/app/shop_pages.py), which puts the products
        # where the markers are: the page body, the page data for the script, and (product page) title and description.
        # The page's template (the same one the page script mounts) goes to /_srv/shop.json for the back end.
        app = '<div id="app"><!--srv:app-->\n%s\n<!--/srv:app--></div>\n<!--srv:data-->' % body
        SRV_TPL[(lang, name)] = tpl
        if name == 'CardBuy':
            hd = re.sub(r'<title>[^<]*</title>\n?|<meta name="description"[^>]*>\n?|<link rel="canonical"[^>]*>\n?|<meta name="robots"[^>]*>\n?', '', hd)
        hd += '\n<!--srv:meta-->'
    return '<!doctype html>\n<html lang="%s" dir="ltr" data-lang="%s" data-langs="%s" data-route="%s">\n<head>\n%s\n</head>\n<body>\n%s%s%s\n%s\n</body>\n</html>\n' % (
        i18n.HREFLANG[lang], DIRS[lang], have, PATH[name], hd, skip, fallback, app, '\n'.join(tail))


SERVED = ('Cards', 'CardBuy')     # the shop pages the back end fills in
SRV_TPL = {}                      # (language, page): its template, for the back end


def shop_export():
    """dist/_srv/shop.json: what the back end needs to serve the shop pages in every language (their strings, the
    search title and description patterns, names for breadcrumbs, the site's address). The page templates themselves
    are SRV_TPL."""
    out = {'domain': DOMAIN, 'brand': CFG['brand'], 'xdef': XDEF, 'og_image': DOMAIN + CFG['og_image'], 'og_image_shop': DOMAIN + og_image('Cards'), 'shop': l10n.SHOP, 'langs': {}}
    for lang in LANGS:
        L = l10n.strings_for(lang, 'cards,shopfaq')
        out['langs'][lang] = {
            'dir': DIRS[lang], 'hreflang': i18n.HREFLANG[lang], 'og': i18n.OG[lang], 'L': L,
            'landing': path_of(lang, 'Cards') + 'index.html', 'product': path_of(lang, 'CardBuy') + 'index.html',
            'cards_path': path_of(lang, 'Cards'), 'home': path_of(lang, 'Main'),
            'shop_name': l10n.key(lang, 'shop.%s.name' % l10n.SHOP), 'nospace': lang in l10n.NOSPACE, 'brand': CFG['brand'],
            'tpl': {'landing': SRV_TPL[(lang, 'Cards')], 'product': SRV_TPL[(lang, 'CardBuy')]}}
    write('/_srv/shop.json', json.dumps(out, ensure_ascii=False, indent=1))


def landmark(tpl):
    """Pages made of sections get one <main> around everything between the site navigation and the footer, so screen
    readers and "skip to content" can find the page's own content."""
    a, b = tpl.find('</nav>'), tpl.rfind('<footer')
    if a < 0 or b < a:
        return tpl
    a += len('</nav>')
    content = re.sub(r'<main(?=[ >])', '<section', tpl[a:b]).replace('</main>', '</section>')
    return tpl[:a] + '\n<main id="main" tabindex="-1">' + content + '</main>\n' + tpl[b:]


def write(path, text, *, newline='\n'):
    full = os.path.join(OUT, path.lstrip('/'))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8', newline=newline).write(text)


def chooser():
    cur = '/choose-language/'
    english = {'zh-CN': 'Chinese (Simplified)', 'zh-TW': 'Chinese (Traditional)', 'en': 'English', 'ja': 'Japanese', 'ko': 'Korean', 'es': 'Spanish',
               'fr': 'French', 'de': 'German', 'pt': 'Portuguese', 'ru': 'Russian'}
    cards = '\n'.join('<a href="%s" lang="%s" hreflang="%s" data-dir="%s" style="background: #f5f5f7; border-radius: 18px; padding: 24px 28px; box-sizing: border-box; '
                      'display: flex; flex-direction: column; gap: 6px; min-height: 108px; color: #1d1d1f"><span style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</span>'
                      '<span lang="en" style="font-size: 14px; line-height: 1.43; color: #6e6e73">%s</span></a>'
                      % (link('/%s/' % DIRS[c], cur), i18n.HREFLANG[c], i18n.HREFLANG[c], DIRS[c], i18n.NATIVE[c], english[c]) for c in LANGS)
    avail = {DIRS[c]: [PATH[p[0]] for p in PAGES if exists(c, p[0])] + BLOG.routes(c) for c in LANGS}
    js = '''(function () {
  var want = location.hash.slice(1), avail = %s, links = document.querySelectorAll('a[data-dir]');
  if (!/^[a-z0-9\\/-]*$/.test(want)) return;
  for (var i = 0; i < links.length; i++) {
    var dir = links[i].getAttribute('data-dir');
    // a product page of the shop (/cards/<slug>/) is made by the back end for every language that has the shop
    var ok = avail[dir] && (avail[dir].indexOf(want) >= 0 || (%s && /^cards\\/[a-z0-9][a-z0-9-]*\\/$/.test(want) && avail[dir].indexOf('cards/') >= 0));
    if (ok) {
      var state = MacyunRT.languageState(location.search, '', want, function (path) { return avail[dir].indexOf(path) >= 0 || /^cards\\/[a-z0-9-]+\\/$/.test(path); }, dir);
      links[i].href = links[i].getAttribute('href').replace(/index\\.html$/, '') + want + %s + state;
    }
  }
})();''' % (json.dumps(avail), 'false' if REL else 'true', json.dumps('index.html' if REL else ''))
    body = '''<nav aria-label="Main" style="background: rgba(251,251,253,0.8); border-bottom: 1px solid rgba(0,0,0,0.08)">
<div style="%s; display: flex; align-items: center; min-height: 44px">%s</div>
</nav>
<main style="%s; padding-top: 64px; padding-bottom: 104px">
<h1 style="font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08">Choose your language</h1>
<div style="margin-top: 48px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%%), 1fr)); gap: 20px">
%s
</div>
</main>''' % (common.W, brand_image(common.brand_link(link('/%s/' % DIRS[XDEF], cur)), cur), common.W, cards)
    write(cur + 'index.html', '<!doctype html>\n<html lang="en" dir="ltr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
          '<title>Choose your language – %s</title>\n<meta name="robots" content="noindex, follow">\n<link rel="canonical" href="%s">\n<link rel="stylesheet" href="%s">\n%s\n</head>\n<body>\n%s\n<script src="%s"></script>\n<script>%s</script>\n</body>\n</html>\n'
          % (CFG['brand'], DOMAIN + cur, asset('site.css', cur), icon_links(cur) + ('' if REL else '\n' + csp([js])), body, asset('site.js', cur), js))


# ---- the blog (sitepkg/blog.py) ----------------------------------------------------------------------------------------
# /<language>/blog/ and its pages, /<language>/blog/<category>/, /<language>/blog/<address>/ and /<language>/blog/feed.xml,
# in each language that has articles. The site's own navigation and footer go around them, translated like every page.
BLOG_SITEMAP = []      # (url, path, date or None) of every blog page
BLOG_IMAGES = {}       # (address, file) -> (site path, version, width, height)
BAND = {'Main': None, 'MacMini': 'mac', 'MacStudio': 'mac', 'Compare': 'mac', 'Providers': 'mac', 'Hosting': 'mac', 'Cards': 'claude',
        'Pricing': 'mac', 'About': 'mac'}   # pages that show the latest articles
# Pages that show chosen articles instead (the ones the language has, in this order; the category's latest fill the rest).
BAND_POSTS = {
    'UseClaude': ('mac', ['claude-code-on-a-rented-mac', 'claude-code-24-7-on-a-remote-mac', 'claude-code-errors-on-macos', 'claude-code-vs-claude-app']),
    'UseIOS': ('mac', ['ios-apps-with-claude-code-on-a-remote-mac', 'remote-access-mac-from-windows', 'mac-mini-or-mac-studio']),
    'UseAuto': ('mac', ['mac-mini-running-24-7', 'claude-code-24-7-on-a-remote-mac', 'inside-our-phnom-penh-data-center']),
    'Security': ('mac', ['is-a-rented-mac-safe', 'remote-mac-security-checklist', 'bare-metal-vs-virtual-mac']),
    'Pricing': ('mac', ['mac-rental-pricing', 'rent-vs-buy-mac', 'short-term-mac-rental']),
}
_FRAMES = {}


def blog_path(lang, category='', page=1):
    return '/%s/blog/%s%s' % (DIRS[lang], (category + '/') if category else '', ('page/%d/' % page) if page > 1 else '')


def blog_key(lang):
    return lambda k: l10n.key(lang, k)


def blog_asset(slug, name):
    """A picture of an article, copied to /assets/blog/<address>/ (pictures wider than 1440 pixels are reduced)."""
    if (slug, name) not in BLOG_IMAGES:
        src = os.path.join(blog.ROOT, slug, name)
        dest = '/assets/blog/%s/%s' % (slug, name)
        full = os.path.join(OUT, dest.lstrip('/'))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        w = h = None
        try:
            from PIL import Image
            with Image.open(src) as im:
                w, h = im.size
                if w > 1440 and not name.lower().endswith('.gif'):
                    w, h = 1440, round(h * 1440 / w)
                    small = im.convert('RGB') if name.lower().endswith(('.jpg', '.jpeg')) else im
                    small.resize((w, h), Image.LANCZOS).save(full, quality=86, optimize=True)
                else:
                    shutil.copyfile(src, full)
        except ImportError:
            shutil.copyfile(src, full)
        with open(full, 'rb') as f:
            BLOG_IMAGES[(slug, name)] = (dest, hashlib.sha256(f.read()).hexdigest()[:10], w, h)
    return BLOG_IMAGES[(slug, name)]


def blog_img(slug, name, alt, cur, eager=False):
    dest, v, w, h = blog_asset(slug, name)
    size = ' width="%d" height="%d"' % (w, h) if w else ''
    return '<img src="%s?v=%s"%s alt="%s"%s decoding="async">' % (url_of(dest, cur), v, size, alt, '' if eager else ' loading="lazy"')


def blog_links(html, lang, cur, slug=None):
    """The blog's address tokens (sitepkg/blog.py) -> links for the page at cur."""
    def one(m):
        kind, arg = m.group(1), m.group(2)
        if kind == 'PAGE':
            return link(path_of(lang, arg), cur)
        if kind == 'POST':
            return link('/%s/blog/%s/' % (DIRS[lang], arg), cur)
        category, _, page = arg.partition('|')
        return link(blog_path(lang, category, int(page or 1)), cur)
    html = re.sub(r'@@(PAGE|POST|BLOG):([^@]*)@@', one, html)
    html = re.sub('@@IMG:([^@\x01]+)\x01([^@\x01]*)(\x01eager)?@@', lambda m: blog_img(slug, m.group(1), m.group(2), cur, bool(m.group(3))), html)
    return html.replace('@@W@@', common.W).replace('@@BLOG_HREF@@', link(blog_path(lang), cur))


def blog_band(tpl, lang, name, cur):
    """The latest articles above the footer of the home, Mac and Claude pages, in languages that have some."""
    if lang not in BLOG_LANGS:
        return tpl
    if name in BAND_POSTS and BLOG.in_category(lang, BAND_POSTS[name][0]):
        key, (category, slugs) = blog_key(lang), BAND_POSTS[name]
        by_slug = {p.slug: p for p in BLOG.in_category(lang, None)}
        posts = [by_slug[s] for s in slugs if s in by_slug]
        posts = (posts + [p for p in BLOG.in_category(lang, category) if p not in posts])[:3]
        html = blog.band(posts, key, key('blog.section.' + category), '@@BLOG:%s@@' % category)
        at = tpl.rfind('<footer')
        tpl = tpl[:at] + html + '\n' + tpl[at:]
    elif name in BAND and BLOG.in_category(lang, BAND[name]):
        key, category = blog_key(lang), BAND[name]
        title = key('blog.latest') if category is None else key('blog.section.' + category)
        html = blog.band(BLOG.in_category(lang, category)[:3], key, title, '@@BLOG:%s@@' % (category or ''))
        at = tpl.rfind('<footer')
        tpl = tpl[:at] + html + '\n' + tpl[at:]
    return blog_links(tpl, lang, cur)


def blog_frame(lang, depth):
    """The site's navigation and footer (with a breadcrumb of depth items) around @@BLOG_MAIN@@, in one language."""
    if (lang, depth) not in _FRAMES:
        crumbs = [('@@CRUMB%d@@' % k, '@@CRUMB%d_HREF@@' % k if k < depth else None) for k in range(1, depth + 1)]
        src = common.page('blog', '\n\n'.join([common.NAV, '@@BLOG_MAIN@@', common.footer('', crumbs)]))
        _FRAMES[(lang, depth)] = split(l10n.localize(src, lang))[0]
    return _FRAMES[(lang, depth)]


def blog_head(lang, cur, info, body):
    e = lambda t: H.escape(t, quote=True)
    key = blog_key(lang)
    h = ['<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">', '<title>%s</title>' % e(info['title']),
         '<meta http-equiv="content-language" content="%s">' % content_language(lang),
         '<meta name="applicable-device" content="pc,mobile">', '<meta http-equiv="Cache-Control" content="no-transform">',
         '<meta name="theme-color" content="#ffffff">', '<meta name="format-detection" content="telephone=no">',
         icon_links(cur), '<link rel="manifest" href="%s">' % asset('site.webmanifest', cur),
         '<meta name="description" content="%s">' % e(info['desc'])]
    if info.get('kw'):
        h.append('<meta name="keywords" content="%s">' % e(info['kw']))
    h.append('<link rel="canonical" href="%s">' % (DOMAIN + cur))
    alts = info['alternates']
    if alts:
        for c in LANGS:
            if c in alts:
                h.append('<link rel="alternate" hreflang="%s" href="%s">' % (i18n.HREFLANG[c], DOMAIN + alts[c]))
        h.append('<link rel="alternate" hreflang="x-default" href="%s">' % (DOMAIN + alts[XDEF if XDEF in alts else next(c for c in LANGS if c in alts)]))
    image, iw, ih = info['image']
    h += ['<meta property="og:type" content="%s">' % info['og_type'], '<meta property="og:site_name" content="%s">' % e(CFG['brand']),
          '<meta property="og:title" content="%s">' % e(info.get('og_title') or info['title']), '<meta property="og:description" content="%s">' % e(info['desc']),
          '<meta property="og:url" content="%s">' % (DOMAIN + cur), '<meta property="og:image" content="%s">' % (DOMAIN + image),
          '<meta property="og:locale" content="%s">' % i18n.OG[lang]]
    if iw:
        h += ['<meta property="og:image:width" content="%d">' % iw, '<meta property="og:image:height" content="%d">' % ih]
    h += ['<meta property="og:locale:alternate" content="%s">' % i18n.OG[c] for c in LANGS if c != lang and c in alts]
    for prop, value in info.get('article', []):
        h.append('<meta property="article:%s" content="%s">' % (prop, e(value)))
    h += ['<meta name="twitter:card" content="summary_large_image">', '<meta name="twitter:title" content="%s">' % e(info.get('og_title') or info['title']),
          '<meta name="twitter:description" content="%s">' % e(info['desc'])]
    h.append('<link rel="alternate" type="application/rss+xml" title="%s" href="%s">' % (e(key('blog.meta.title')), url_of(blog_path(lang) + 'feed.xml', cur)))
    h.append('<script>%s</script>' % HEADJS)
    h.append('<link rel="stylesheet" href="%s">' % asset('site.css', cur))
    for block in info['ld'] + [b for b in [crumbs(body, cur)] if b]:
        h.append('<script type="application/ld+json">%s</script>' % json.dumps(block, ensure_ascii=False).replace('</', '<\\/'))
    return '\n'.join(h)


def blog_write(lang, cur, trail, main, info):
    """One blog page: the content in the site's frame, its links made, written, and listed for the sitemap."""
    tpl = blog_frame(lang, len(trail)).replace('@@BLOG_MAIN@@', main)
    for k, (label, href) in enumerate(trail, 1):
        tpl = tpl.replace('@@CRUMB%d@@' % k, H.escape(label, quote=False))
        if href:
            tpl = tpl.replace('@@CRUMB%d_HREF@@' % k, href)
    tpl = blog_links(map_links(tpl, lang, cur), lang, cur, info.get('slug'))
    body = landmark(brand_image(tpl, cur))
    hd = blog_head(lang, cur, info, body)
    if not REL:
        hd = hd.replace('<meta name="viewport"', csp([HEADJS], analytics=True) + '\n<meta name="viewport"', 1)
    skip = '<a class="skip-content" href="#main">%s</a>\n' % H.escape(l10n.key(lang, 'ui.skip_content'))
    have = ' '.join(DIRS[c] for c in LANGS if c in (info['alternates'] or {lang: 1}))
    write(cur + 'index.html', '<!doctype html>\n<html lang="%s" dir="ltr" data-lang="%s" data-langs="%s" data-route="%s">\n<head>\n%s\n</head>\n<body>\n%s'
          '<div id="app">\n%s\n</div>\n<script src="%s" defer></script>\n</body>\n</html>\n' % (
              i18n.HREFLANG[lang], DIRS[lang], have, cur.split('/', 2)[2], hd, skip, body, asset('site.js', cur)))
    BLOG_SITEMAP.append((DOMAIN + cur, cur, info.get('lastmod')))


def blog_pages():
    publisher = {'@type': 'Organization', 'name': CFG['brand'], 'logo': {'@type': 'ImageObject', 'url': DOMAIN + (CFG.get('logo') or '/assets/icon-512.png')}}
    for lang in BLOG_LANGS:
        key, d, hl = blog_key(lang), DIRS[lang], i18n.HREFLANG[lang]
        own = l10n.strings(lang)
        cat_image = {'mac': CFG['og_image'], 'claude': og_image('Cards')}
        for category in [None] + BLOG.categories(lang):
            posts = BLOG.in_category(lang, category)
            for page in range(1, max(1, -(-len(posts) // blog.PER_PAGE)) + 1):
                cur = blog_path(lang, category or '', page)
                if category:
                    title, desc = key('blog.cat.%s.title' % category), key('blog.cat.%s.desc' % category)
                    kw = own.get('@blog.cat.%s.kw' % category)
                    trail = [(key('blog.nav'), '@@BLOG:@@'), (key('blog.cat.' + category), None)]
                else:
                    title, desc, kw = key('blog.meta.title'), key('blog.meta.desc'), own.get('@blog.meta.kw')
                    trail = [(key('blog.nav'), None)]
                if page > 1:      # each further page of a list stands alone: its own title, no language versions
                    label = key('blog.page').format(n=page)
                    title, desc, alternates = '%s – %s' % (title, label), '%s – %s' % (label, desc), {}
                else:
                    alternates = {c: blog_path(c, category or '') for c in BLOG_LANGS if category is None or category in BLOG.categories(c)}
                shown = posts[(page - 1) * blog.PER_PAGE:page * blog.PER_PAGE]
                items = [{'@type': 'BlogPosting', 'headline': p.title, 'url': DOMAIN + '/%s/blog/%s/' % (d, p.slug), 'datePublished': p.date.isoformat()} for p in shown]
                if category:
                    ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': title, 'description': desc, 'url': DOMAIN + cur, 'inLanguage': hl,
                          'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': it['url']} for i, it in enumerate(items)]}}
                else:
                    ld = {'@context': 'https://schema.org', '@type': 'Blog', 'name': title, 'description': desc, 'url': DOMAIN + cur, 'inLanguage': hl,
                          'publisher': publisher, 'blogPost': items}
                blog_write(lang, cur, trail, blog.listing(BLOG, lang, category, page, key),
                           {'title': title, 'desc': desc, 'kw': kw, 'alternates': alternates, 'og_type': 'website', 'ld': [ld],
                            'image': (cat_image.get(category, CFG['og_image']), 1200, 630)})
        for post in BLOG.posts[lang]:
            cur = '/%s/blog/%s/' % (d, post.slug)
            url = DOMAIN + cur
            if post.cover:
                path, v, w, h = blog_asset(post.slug, post.cover)
                image = (path + '?v=' + v, w, h)
            else:
                image = (cat_image[post.category], 1200, 630)
            author = {'@type': 'Person', 'name': post.author, **({'url': post.author_url} if post.author_url else {})} if post.author else {'@type': 'Organization', 'name': CFG['brand'], 'url': DOMAIN + path_of(lang, 'Main')}
            ld = [{'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': post.title[:110], 'description': post.description,
                   'datePublished': post.date.isoformat(), 'dateModified': post.updated.isoformat(), 'author': author, 'publisher': publisher,
                   'mainEntityOfPage': {'@type': 'WebPage', '@id': url}, 'url': url, 'inLanguage': hl, 'image': [DOMAIN + image[0]],
                   'articleSection': key('blog.cat.' + post.category), **({'keywords': post.keywords} if post.keywords else {})}]
            if post.faq:
                ld.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'inLanguage': hl,
                           'mainEntity': [{'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in post.faq]})
            trail = [(key('blog.nav'), '@@BLOG:@@'), (key('blog.cat.' + post.category), '@@BLOG:%s@@' % post.category), (post.title, None)]
            blog_write(lang, cur, trail, blog.article(BLOG, post, key),
                       {'title': post.seo_title or '%s – %s' % (post.title, CFG['brand']), 'og_title': post.title, 'desc': post.description,
                        'kw': post.keywords, 'alternates': {c: '/%s/blog/%s/' % (DIRS[c], post.slug) for c in BLOG.versions(post.slug) if c in LANGS},
                        'og_type': 'article', 'ld': ld, 'image': image, 'slug': post.slug, 'lastmod': post.updated.isoformat(),
                        'article': [('published_time', post.date.isoformat()), ('modified_time', post.updated.isoformat()),
                                    ('section', key('blog.cat.' + post.category))]})
        x = lambda t: H.escape(t, quote=False)
        items = ''.join('<item><title>%s</title><link>%s</link><guid isPermaLink="true">%s</guid><pubDate>%s</pubDate><category>%s</category>'
                        '<description>%s</description></item>\n' % (x(p.title), DOMAIN + '/%s/blog/%s/' % (d, p.slug), DOMAIN + '/%s/blog/%s/' % (d, p.slug),
                                                                     blog.rss_date(p.date), x(key('blog.cat.' + p.category)), x(p.description))
                        for p in BLOG.posts[lang][:20])
        write(blog_path(lang) + 'feed.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
              '<title>%s</title>\n<link>%s</link>\n<description>%s</description>\n<language>%s</language>\n<lastBuildDate>%s</lastBuildDate>\n'
              '<atom:link href="%s" rel="self" type="application/rss+xml"/>\n%s</channel>\n</rss>\n' % (
                  x(key('blog.meta.title')), DOMAIN + blog_path(lang), x(key('blog.meta.desc')), hl.lower(),
                  blog.rss_date(max(p.updated for p in BLOG.posts[lang])), DOMAIN + blog_path(lang) + 'feed.xml', items))


def fingerprint(path):
    """What a reader of the page sees (text, links, images), without the asset hashes that change with every build."""
    h = open(os.path.join(OUT, path.lstrip('/') + 'index.html'), encoding='utf-8').read()
    h = re.sub(r'<script\b.*?</script>|<style\b.*?</style>|<meta http-equiv="Content-Security-Policy"[^>]*>', '', h, flags=re.S)
    h = re.sub(r'(?:\.[0-9a-f]{10}(?=[.-])|[?&]v=[0-9a-f]{10}|-[0-9a-f]{10}-)', '', h)
    return hashlib.sha256(re.sub(r'\s+', ' ', h).encode('utf-8')).hexdigest()[:16]


def dates(pages):
    """The sitemap date of each page: the day its content last changed, compared with the last published build
    (STATE), or for an article the date it says it was updated. The new state and the list of changed addresses (for tools/push_urls.py) go to /_srv/."""
    try:
        old = json.load(open(STATE, encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    new, changed, out = {}, [], []
    for url, path, written in pages:      # written: an article's own date (its updated date), used as it is
        fp = fingerprint(path)
        if url in old and old[url][0] == fp:
            new[url] = old[url]
        else:
            new[url] = [fp, today]
            changed.append(url)
        out.append((url, written or new[url][1]))
    if not REL:
        write('/_srv/build-state.json', json.dumps(new, indent=0, sort_keys=True))
        write('/_srv/changed-urls.txt', ''.join(u + '\n' for u in changed))
    return out


def extras(bundles):
    home = link('/%s/' % DIRS[XDEF], '/')
    for credit in PHOTO_CREDITS.values():
        if page := credit.get('page'):
            directory = posixpath.dirname(page)
            write(page, '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                  '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                  '<meta name="robots" content="noindex, follow">\n<title>Photo credit – MacYun</title>\n'
                  '<link rel="stylesheet" href="%s">\n</head>\n<body>\n'
                  '<main style="%s; padding-top: 64px"><h1>Photo credit</h1>'
                  '<p style="margin-top: 16px">%s</p></main>\n</body>\n</html>\n'
                  % (asset('site.css', directory), common.W, credit_line(credit, 'en')))
    if REL:   # the preview opens on a review index: every language and every page, one click away
        names = {p[0]: p[1] for p in PAGES}
        rows = ''.join('<tr><th scope="row" style="text-align: left; padding: 10px 16px 10px 0; white-space: nowrap">%s</th>%s</tr>' % (
            i18n.NATIVE[c], ''.join('<td style="padding: 10px 14px 10px 0">%s</td>' % (('<a href="%s">%s</a>' % (link(path_of(c, p[0]), '/'), names[p[0]])) if exists(c, p[0]) else '<span style="color: #86868b">英文版</span>') for p in PAGES)) for c in LANGS)
        write('/index.html', '<!doctype html>\n<html lang="zh-Hans">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>MacYun 多语言网站预览</title>\n<meta name="robots" content="noindex">\n<link rel="stylesheet" href="assets/site.css">\n</head>\n<body>\n'
              '<main style="max-width: 1400px; margin: 0 auto; padding: 48px 22px 80px">\n<h1 style="font-size: 40px; font-weight: 600; line-height: 1.1">MacYun 多语言网站预览</h1>\n'
              '<p style="margin-top: 12px; font-size: 17px; line-height: 1.47; color: #6e6e73">10 种语言的全部页面。点任意一格打开对应页面；页面里的导航、按钮和语言入口都可以继续点。这一页只用于预览，不属于正式网站。</p>\n'
              '<div style="margin-top: 32px; overflow-x: auto"><table style="border-collapse: collapse; font-size: 14px; line-height: 1.43">%s</table></div>\n'
              '<p style="margin-top: 32px; font-size: 17px; line-height: 2">博客：%s</p>\n</main>\n</body>\n</html>\n' % (
                  rows, ' · '.join('<a href="%s">%s</a>' % (link(blog_path(c), '/'), i18n.NATIVE[c]) for c in BLOG_LANGS) or '还没有文章'))
    if not REL:
        write('/index.html', '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>%s</title>\n<link rel="canonical" href="%s/%s/">\n'
              '<meta http-equiv="refresh" content="0; url=%s">\n<meta name="robots" content="noindex, follow">\n</head>\n<body>\n<p><a href="%s">MacYun</a></p>\n</body>\n</html>\n'
              % (CFG['brand'], DOMAIN, DIRS[XDEF], home, home))
    links = ' · '.join('<a href="%s" lang="%s" hreflang="%s">%s</a>' % (link('/%s/' % DIRS[c], '/'), i18n.HREFLANG[c], i18n.HREFLANG[c], i18n.NATIVE[c]) for c in LANGS)
    page404 = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Page not found – %s</title>\n'
               '<meta name="robots" content="noindex">\n@@HEAD@@\n<link rel="stylesheet" href="%s">\n</head>\n<body>\n<main style="%s; padding-top: 104px; padding-bottom: 104px; text-align: center">\n'
               '<h1 style="font-size: 40px; font-weight: 600; line-height: 1.1">Page not found</h1>\n<p style="margin-top: 14px; font-size: 21px; line-height: 1.38; color: #6e6e73">The page you are looking for does not exist or has moved.</p>\n'
               '<p style="margin-top: 32px; font-size: 17px; line-height: 2">%s</p>\n</main>\n</body>\n</html>\n' % (CFG['brand'], asset('site.css', '/'), common.W, links))
    write('/404.html', page404.replace('@@HEAD@@', icon_links('/') + ('' if REL else '\n' + csp([]))))
    for c in LANGS:      # the same page in each language, for a missing address under /<language>/ (deploy/Caddyfile)
        cur = '/%s/' % DIRS[c]
        others = ' · '.join('<a href="%s" lang="%s" hreflang="%s">%s</a>' % (link('/%s/' % DIRS[o], cur), i18n.HREFLANG[o], i18n.HREFLANG[o], i18n.NATIVE[o]) for o in LANGS if o != c)
        e = lambda t: H.escape(t, quote=False)
        local404 = ('<!doctype html>\n<html lang="%s">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                    '<title>%s – %s</title>\n<meta name="robots" content="noindex">\n@@HEAD@@\n<link rel="stylesheet" href="%s">\n</head>\n<body>\n'
                    '<main style="%s; padding-top: 104px; padding-bottom: 104px; text-align: center">\n<h1 style="font-size: 40px; font-weight: 600; line-height: 1.1">%s</h1>\n'
                    '<p style="margin-top: 14px; font-size: 21px; line-height: 1.38; color: #6e6e73">%s</p>\n'
                    '<p style="margin-top: 32px; font-size: 17px"><a href="%s" style="color: #0066cc">%s</a></p>\n'
                    '<p style="margin-top: 24px; font-size: 14px; line-height: 2; color: #6e6e73">%s</p>\n</main>\n</body>\n</html>\n') % (
            i18n.HREFLANG[c], e(l10n.key(c, 'p404.title')), CFG['brand'], asset('site.css', cur), common.W, e(l10n.key(c, 'p404.title')),
            e(l10n.key(c, 'p404.body')), link(path_of(c, 'Main'), cur), e(l10n.key(c, 'p404.home')), others)
        write(cur + '404.html', local404.replace('@@HEAD@@', icon_links(cur) + ('' if REL else '\n' + csp([]))))
    pages = []
    for name, _, _, path, index, _, _ in PAGES:
        if index:
            pages += [(DOMAIN + path_of(c, name), path_of(c, name), None) for c in LANGS if exists(c, name)]
    pages += BLOG_SITEMAP
    # The dynamic shop sitemap lists the shop landing pages as well as its published products.
    shop_urls = {DOMAIN + path_of(c, 'Cards') for c in LANGS}
    urls = ['  <url><loc>%s</loc><lastmod>%s</lastmod></url>' % (H.escape(url), day)
            for url, day in dates(pages) if url not in shop_urls]
    if not REL:
        write('/sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % '\n'.join(urls))
        # Clean-param: Yandex folds addresses that differ only by these parameters into one (other engines ignore the line)
        public_reads = ('config', 'prices', 'stock', 'cards')
        render_rules = ''.join('Allow: /api/%s$\nAllow: /api/%s?\n' % (p, p) for p in public_reads)
        write('/robots.txt', 'User-agent: *\nDisallow: /api/\n' + render_rules + 'Allow: /api/cards/products/\n'
              'Allow: /api/v1/llms.txt\nAllow: /api/v1/openapi.json\nDisallow: /admin\nDisallow: /_srv/\n'
              'Clean-param: utm_source&utm_medium&utm_campaign&utm_term&utm_content&yclid&ysclid&gclid&fbclid&from&ref\n\n'
              'Sitemap: %s/sitemap.xml\nSitemap: %s/sitemap-cards.xml\n' % (DOMAIN, DOMAIN))
        key = (CFG.get('indexnow_key') or '').strip()
        if key:      # IndexNow (Bing, Yandex and others): the key file proves we own the site; tools/push_urls.py sends the addresses
            if not re.fullmatch(r'[A-Za-z0-9-]{8,128}', key):
                raise SystemExit('site.config.json indexnow_key: 8–128 letters, digits or -')
            write('/%s.txt' % key, key)
        if os.path.isdir(VERIFY_DIR):
            for f in sorted(os.listdir(VERIFY_DIR)):
                if f != 'README.md' and os.path.isfile(os.path.join(VERIFY_DIR, f)):
                    shutil.copyfile(os.path.join(VERIFY_DIR, f), os.path.join(OUT, f))
        write('/_redirects', '/  /%s/  301\n' % DIRS[XDEF])
        # RFC 9116: where to report a security problem. Expires must be within a year; every deploy rebuilds it.
        mail = (CFG.get('business', {}).get('support_email') or '').strip()
        sec = ['Contact: mailto:%s' % mail] if mail else []
        sec += ['Contact: %s%s' % (DOMAIN, path_of(XDEF, 'Support')),
                'Expires: %sT00:00:00Z' % (datetime.date.today() + datetime.timedelta(days=360)).isoformat(),
                'Preferred-Languages: en, zh', 'Canonical: %s/.well-known/security.txt' % DOMAIN]
        write('/.well-known/security.txt', '\n'.join(sec) + '\n')
    for name, contents in bundles.items():
        write('/assets/' + name, contents, newline='\n')
        if not REL:
            write('/assets/' + SITE_BUNDLES[name], contents, newline='\n')
    for file in GALLERY_FILES:
        shutil.copyfile(os.path.join(HERE, 'web', file), os.path.join(OUT, 'assets', file))
    shutil.copytree(os.path.join(HERE, 'web', 'gallery'), os.path.join(OUT, 'assets', 'gallery'))
    for f in os.listdir(ICON_DIR):
        shutil.copy(os.path.join(ICON_DIR, f), os.path.join(OUT, 'assets', f))
    shutil.copy(os.path.join(ICON_DIR, 'favicon.ico'), os.path.join(OUT, 'favicon.ico'))   # browsers ask for /favicon.ico on their own
    write('/assets/site.webmanifest', json.dumps({'name': CFG['brand'], 'short_name': CFG['brand'], 'start_url': '/', 'display': 'browser',
                                                   'background_color': '#ffffff', 'theme_color': '#ffffff',
                                                   'icons': [{'src': '/assets/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                                                             {'src': '/assets/icon-512.png', 'sizes': '512x512', 'type': 'image/png'}]}, indent=1))
    if not os.path.exists(os.path.join(OUT, 'assets', 'og.png')):      # web/icons/og.png is used when it exists
        try:
            share_image(os.path.join(OUT, 'assets', 'og.png'))
        except Exception as err:
            print('og image not written:', err)
    return len(urls)


def report():
    """What still stands between this build and launch, written to tools/build-report.json (read by deploy/preflight.sh)."""
    missing = sorted({k for keys in biz.MISSING.values() for k in keys})
    need = sorted({biz.REQUIRED.get(k, k) for k in missing})
    photos = sorted(s for s in GLYPH if not photo_source(s))
    out = {'domain': DOMAIN, 'domain_is_placeholder': 'example.com' in DOMAIN, 'business_missing': need,
           'unknown_labels': {k: sorted(v) for k, v in biz.UNKNOWN.items()}, 'photos_missing': photos, 'preview': REL}
    if not REL:
        report_file = OUT + '.build-report.json' if args.output else os.path.join(HERE, 'build-report.json')
        with open(report_file, 'w', encoding='utf-8', newline='\n') as output:
            json.dump(out, output, ensure_ascii=False, indent=1)
    blockers = need + (['正式域名 domain'] if out['domain_is_placeholder'] else []) + ['未知占位 %s: %s' % kv for kv in out['unknown_labels'].items()]
    if blockers:
        print('未就绪，上线前需要补齐（tools/site.config.json）：\n  - ' + '\n  - '.join(blockers))
    if photos:
        print('还没有实拍照片的位置：' + '、'.join(photos))


def main():
    build_brand_marks()
    bundles = {'site.js': site_js(), 'site.css': site_css()}
    for name, contents in bundles.items():
        stem, ext = name.split('.')
        digest = hashlib.sha256(contents.encode('utf-8')).hexdigest()[:10]
        SITE_BUNDLES[name] = f'{stem}.{digest}.{ext}'
    for file in (BRAND_MARK, 'favicon.ico', 'apple-touch-icon.png'):
        with open(os.path.join(ICON_DIR, file), 'rb') as source:
            VERSION[file] = hashlib.sha256(source.read()).hexdigest()[:10]
    for file in GALLERY_FILES:
        with open(os.path.join(HERE, 'web', file), 'rb') as source:
            VERSION[file] = hashlib.sha256(source.read()).hexdigest()[:10]
    tpls = templates()
    jobs, meta = [], {}
    for lang in LANGS:
        for name in tpls:
            if not exists(lang, name):
                continue
            cur = path_of(lang, name)
            source = tpls[name] if lang in BLOG_LANGS else BLOG_LINK.sub('', tpls[name])     # the footer's blog link
            tpl, script, props = split(l10n.localize(source, lang))
            if not CFG.get('claude_new_badge', True):      # the "new" label beside the Claude entry and on the home page band
                tpl = re.sub(r'<span class="gn-new">[^<]*</span>|<p class="new-tag"[^>]*>[^<]*</p>\n?', '', tpl)
            if not REL:      # the deployed site talks to the back end; the preview keeps the sample data
                props = dict(props, live=True)
                if name == 'Register':
                    props['termsVersion'] = CFG.get('business', {}).get('effective_date') or 'initial'
            tpl, script = map_links(tpl, lang, cur), map_links(script, lang, cur)
            tpl = blog_band(tpl, lang, name, cur)
            tpl = brand_image(tpl, cur)
            tpl = tpl.replace('@@CODE_EXAMPLE@@', H.escape(l10n.key(lang, 'ui.code_example'), quote=True))
            if name in GALLERY_PAGES:
                tpl = tpl.replace('@@GALLERY_ASSETS@@', url_of('/assets/gallery', cur))
            tpl = landmark(photos(tpl, cur, lang))
            dynamic = '{{' in tpl or '<sc-' in tpl
            jid = lang + '|' + name
            jobs.append({'id': jid, 'tpl': tpl, 'script': script if dynamic else '', 'props': props})
            meta[jid] = (lang, name, cur, tpl, script, props, dynamic)
    for jid, (lang, name, cur, tpl, script, props, dynamic) in meta.items():
        biz.unknown(tpl, lang)
    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, 'jobs.json'), os.path.join(tmp, 'out.json')
        json.dump(jobs, open(a, 'w', encoding='utf-8'), ensure_ascii=False)
        subprocess.run(['node', os.path.join(HERE, 'web', 'prerender.js'), a, b], check=True)
        rendered = json.load(open(b, encoding='utf-8'))
    for jid, (lang, name, cur, tpl, script, props, dynamic) in meta.items():
        write(cur + 'index.html', document(lang, name, cur, rendered[jid], tpl, script, props, dynamic))
    blog_pages()
    chooser()
    if not REL:
        shop_export()
    n = extras(bundles)
    if l10n.MISSING:
        raise SystemExit('MISSING STRINGS: ' + repr({k: sorted(v)[:12] for k, v in l10n.MISSING.items()}))
    print('%s: %d pages in %d languages, %d sitemap URLs%s' % (os.path.basename(OUT), len(meta), len(LANGS), n, ' (relative links)' if REL else ''))


if __name__ == '__main__':
    destination = OUT
    parent = os.path.dirname(destination)
    if args.output and os.path.exists(destination):
        parser.error('--output must name a new directory')
    os.makedirs(parent, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.macyun-build-', dir=parent) as staging:
        OUT = os.path.join(staging, os.path.basename(destination))
        main()
        previous = os.path.join(staging, '.previous')
        if os.path.exists(destination):
            os.replace(destination, previous)
        try:
            os.replace(OUT, destination)
        except OSError:
            if os.path.exists(previous):
                os.replace(previous, destination)
            raise
        OUT = destination
    if not REL and not args.output:      # a local build remembers itself; a deploy keeps its own state (deploy/deploy.sh)
        shutil.copyfile(os.path.join(OUT, '_srv', 'build-state.json'), STATE)
    report()
