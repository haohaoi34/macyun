"""The shop's landing page and product pages (served with the products in them), their texts in ten languages, the
back office editor, and the description format."""
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest
from sqlalchemy import select

from app import richtext, shop_drafts, shop_pages, shoptext, sitetpl
from app.models import CardProduct, CardProductText, CardSku
from test_cards import product, stock
from test_flow import admin_login, csrf

needs_site = pytest.mark.skipif(shop_pages.dist_dir() is None, reason='the website is not built (tools/site_build.py)')


def claude(db, slug='claude-pro', name='Claude Pro', featured=True, active=True, price=2200):
    p = CardProduct(slug=slug, brand='Claude', name=name, name_en=name, region='个人会员', region_en='Individual plan',
                    featured=featured, active=active, category='membership')
    db.add(p)
    db.flush()
    s = CardSku(product_id=p.id, label='1 个月', price=price)
    db.add(s)
    db.commit()
    return p, s


# ---------- the description format ----------

def test_description_keeps_a_few_safe_tags_and_shows_everything_else_as_text():
    out = richtext.render('## 适合谁\n第一行\n第二行\n\n- **加粗** [官网](https://example.com)\n- 二\n1. 一\n'
                          '<script>alert(1)</script> [坏链接](javascript:alert(1)) <img src=x onerror=alert(1)>')
    assert out.startswith('<h3>适合谁</h3><p>第一行<br>第二行</p><ul><li><strong>加粗</strong> <a href="https://example.com" rel="nofollow noopener">官网</a></li>')
    assert '<ol><li>一</li></ol>' in out
    assert '<script' not in out and '<img' not in out and 'href="javascript' not in out
    assert '&lt;script&gt;' in out and '[坏链接](javascript:alert(1))' in out
    assert richtext.faq('多久发货？\n有现货的\n马上发。\n\nQ: Can I?\nA: Yes\nreally') == [
        {'q': '多久发货？', 'a': '有现货的马上发。'}, {'q': 'Can I?', 'a': 'Yes really'}]
    assert richtext.plain('## Hi\n- **a** [b](https://x)') == 'Hi a b'


def test_texts_fall_back_to_english_and_traditional_chinese_to_simplified(db):
    p, _ = claude(db)
    p.texts.append(CardProductText(lang='zh-CN', name='Claude Pro', intro='中文简介', highlights='一\n二'))
    p.texts.append(CardProductText(lang='en', name='Claude Pro', intro='English intro', faq='Q?\nA.'))
    p.texts.append(CardProductText(lang='ja', name='Claude Pro', intro='日本語の紹介'))
    db.commit()
    assert shoptext.get(p, 'intro', 'ja') == '日本語の紹介'
    assert shoptext.get(p, 'intro', 'de') == 'English intro'
    assert shoptext.get(p, 'intro', 'zh-TW') == '中文简介'
    assert shoptext.get(p, 'region', 'fr') == 'Individual plan'          # not in the texts: the product's own English column
    c = shoptext.content(p, 'ko')
    assert c['highlights'] == ['一', '二'] and c['faq'] == [{'q': 'Q?', 'a': 'A.'}]


# ---------- the back office ----------

def tabs(**by_lang):
    """Form fields of the language tabs: tabs(**{'zh-CN': {'name': …}})."""
    return {'t_%s_%s' % (lang, k): v for lang, row in by_lang.items() for k, v in row.items()}


def test_back_office_edits_every_language_and_copies_chinese_and_english_to_the_product(client, db):
    admin_login(client, db)
    t = csrf(client, '/admin/cards/new')
    page = client.get('/admin/cards/new').text
    assert 'data-langtabs' in page and '繁體中文' in page and 'Русский' in page and '详细说明' in page and '搜索结果标题' in page
    r = client.post('/admin/cards/new', data={'csrf': t, 'slug': 'claude-pro', 'brand': 'Claude', 'active': '1', **tabs(**{
        'zh-CN': {'name': 'Claude Pro', 'region': '个人会员', 'intro': '简介', 'howto': '一\n二', 'highlights': '卖点一'},
        'en': {'name': 'Claude Pro', 'region': 'Individual plan', 'body': '## Who\nYou.'},
        'ja': {'name': 'Claude Pro', 'notes': '注意'}})}, follow_redirects=False)
    assert r.status_code in (302, 303)
    p = db.execute(select(CardProduct)).scalar_one()
    db.refresh(p)
    assert sorted(t.lang for t in p.texts) == ['en', 'ja', 'zh-CN']
    assert (p.name, p.region, p.intro, p.howto, p.region_en) == ('Claude Pro', '个人会员', '简介', '一\n二', 'Individual plan')
    page = client.get('/admin/cards/%d' % p.id).text
    assert '卖点一' in page and '## Who' in page and '注意' in page
    # Chinese and English names are required; an empty language is removed
    r = client.post('/admin/cards/%d' % p.id, data={'csrf': t, 'action': 'product', 'slug': 'claude-pro', 'brand': 'Claude', 'active': '1',
                                                   **tabs(**{'zh-CN': {'name': 'Claude Pro'}, 'en': {'name': ''}})}, follow_redirects=False)
    assert '英文名称' in client.get(r.headers['location']).text
    client.post('/admin/cards/%d' % p.id, data={'csrf': t, 'action': 'product', 'slug': 'claude-pro', 'brand': 'Claude', 'active': '1',
                                               **tabs(**{'zh-CN': {'name': 'Claude Pro'}, 'en': {'name': 'Claude Pro'}})})
    db.expire_all()
    assert sorted(t.lang for t in db.get(CardProduct, p.id).texts) == ['en', 'zh-CN']
    # a reserved address is refused
    r = client.post('/admin/cards/new', data={'csrf': t, 'slug': 'buy', 'brand': 'X', **tabs(**{'zh-CN': {'name': 'X'}, 'en': {'name': 'X'}})},
                    follow_redirects=False)
    assert '网站自己的页面地址' in client.get(r.headers['location']).text
    # the preview is the page's own rendering
    r = client.post('/admin/cards/preview', data={'csrf': t, 'text': '## 标题\n<b>x</b>'})
    assert r.text == '<h3>标题</h3><p>&lt;b&gt;x&lt;/b&gt;</p>'
    assert '1/10 种语言' not in client.get('/admin/cards').text and '2/10 种语言' in client.get('/admin/cards').text


def test_drafts_fill_only_what_is_empty(db):
    p, _ = claude(db)
    p.texts.append(CardProductText(lang='zh-CN', name='Claude Pro', intro='我们自己写的简介'))
    db.commit()
    done = shop_drafts.apply(db)
    db.commit()
    db.refresh(p)
    by = shoptext.by_lang(p)
    assert len(by) == 10 and by['zh-CN'].intro == '我们自己写的简介' and by['de'].body.startswith('## Für wen')
    assert 'intro' not in dict(((s, l), f) for s, l, f in done)[('claude-pro', 'zh-CN')]
    shop_drafts.apply(db, overwrite=True)
    assert by['zh-CN'].intro.startswith('Claude Pro 个人会员')


# ---------- the pages ----------

def blocks(html, kind):
    return [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, flags=re.S) if '"%s"' % kind in m]


@needs_site
def test_landing_page_has_the_products_in_its_html(client, db):
    claude(db)
    product(db)
    claude(db, slug='claude-hidden', name='Hidden', active=False)
    r = client.get('/zh-cn/cards/')
    assert r.status_code == 200 and 'max-age=60' in r.headers['cache-control']
    html = r.text
    assert 'Claude Pro' in html and '/zh-cn/cards/claude-pro/' in html and '/zh-cn/cards/steam-us/' in html and 'Hidden' not in html
    assert '<!--srv:' not in html and 'id="page-data"' in html
    data = json.loads(re.search(r'id="page-data">(.*?)</script>', html, flags=re.S).group(1))
    assert [p['slug'] for p in data['products']] == ['claude-pro', 'steam-us']
    items = blocks(html, 'ItemList')[0]['itemListElement']
    assert [i['url'] for i in items] == ['https://macyun.top/zh-cn/cards/claude-pro/', 'https://macyun.top/zh-cn/cards/steam-us/']
    # by category: the Claude membership under its heading, the other product under "other"; a category with
    # nothing on sale has neither a heading nor a link; the buying guide and questions
    main = html[html.index('<!--srv:') if '<!--srv:' in html else html.index('<div id="app">'):html.index('id="page-data"')]
    assert main.index('id="cards-membership"') < main.index('/zh-cn/cards/claude-pro/') < main.index('id="cards-other"')
    assert main.index('id="cards-other"') < main.index('/zh-cn/cards/steam-us/')
    assert 'id="cards-gift_card"' not in main and '#cards-gift_card' not in main
    assert '#cards-membership' in main and '暂无上架商品' not in main
    assert '选购指南' in main and '常见问题' in main and len(blocks(html, 'FAQPage')) == 0
    en = client.get('/en/cards/').text
    assert 'Buying guide' in en and '/en/cards/claude-pro/' in en


@needs_site
def test_product_page_shows_each_offer_and_its_localized_canonical(client, db):
    p, s = claude(db)
    s.label_en = 'One month'
    s2 = CardSku(product_id=p.id, label='3 个月', label_en='Three months', price=6400, preorder=True)
    db.add(s2)
    p.texts.append(CardProductText(lang='en', name='Claude Pro', intro='For one person.', highlights='Fast\nSafe',
                                   body='## Who\n<script>x</script>', faq='Can I?\nYes.', seo_title=''))
    p.texts.append(CardProductText(lang='zh-CN', name='Claude Pro', seo_desc='自己写的描述'))
    p.texts.append(CardProductText(lang='zh-TW', intro='訂閱一個月'))
    db.commit()
    stock(db, s, 'CL-1')
    html = client.get('/en/cards/claude-pro/').text
    assert '<title>Claude Pro – MacYun</title>' in html
    assert 'noindex' not in html and '<link rel="canonical" href="https://macyun.top/en/cards/claude-pro/">' in html
    assert len(re.findall(r'<link rel="alternate" hreflang=', html)) == 4  # zh-CN, zh-TW, en and x-default
    assert '<meta name="description" content="For one person. 1 month · $22 · In stock">' in html
    assert '<h3>Who</h3><p>&lt;script&gt;x&lt;/script&gt;</p>' in html and '<script>x</script>' not in html
    body = html[html.index('<div id="app">'):html.index('id="page-data"')]
    assert 'About this product' in body and 'Before you buy' not in body          # no notes: no section
    prod = blocks(html, 'Product')[0]
    assert [(o['name'], o['price'], o['availability'].split('/')[-1]) for o in prod['offers']] == [
        ('1 month', '22.00', 'InStock'), ('3 months', '64.00', 'PreOrder')]
    assert prod['brand']['name'] == 'Claude'
    assert '<dt>1 month</dt><dd>$22 · In stock</dd>' in body
    assert '<dt>3 months</dt><dd>$64 · Pre-order</dd>' in body
    _, cfg = shop_pages.SITE.config()
    assert [i['name'] for i in blocks(html, 'BreadcrumbList')[0]['itemListElement']] == [
        'MacYun', cfg['langs']['en']['shop_name'], 'Claude Pro']
    assert blocks(html, 'FAQPage')[0]['mainEntity'][0]['name'] == 'Can I?'
    assert '<meta name="description" content="自己写的描述">' in client.get('/zh-cn/cards/claude-pro/').text
    de = client.get('/de/cards/claude-pro/').text
    assert 'For one person.' in de and '<link rel="canonical" href="https://macyun.top/en/cards/claude-pro/">' in de
    assert '<link rel="canonical" href="https://macyun.top/zh-tw/cards/claude-pro/">' in client.get('/zh-tw/cards/claude-pro/').text
    assert '#cards/buy/' not in html and html.count('/choose-language/#cards/claude-pro/') >= 2   # language links keep the product


@needs_site
def test_addresses_old_links_missing_products_and_the_sitemap(client, db):
    _, cfg = shop_pages.SITE.config()
    shop_urls = {cfg['domain'] + lang['cards_path'] for lang in cfg['langs'].values()}
    loc = '{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc'
    empty = ET.fromstring(client.get('/sitemap-cards.xml').content)
    assert sorted(node.text for node in empty.findall(loc)) == sorted(shop_urls)
    static = ET.parse(os.path.join(shop_pages.dist_dir(), 'sitemap.xml'))
    assert shop_urls.isdisjoint(node.text for node in static.findall(loc))
    claude(db)
    claude(db, slug='claude-off', name='Off', active=False)
    _, off = claude(db, slug='no-skus')
    off.active = False
    db.commit()
    r = client.get('/ja/cards/buy/?p=claude-pro', follow_redirects=False)
    assert r.status_code == 301 and r.headers['location'] == '/ja/cards/claude-pro/'
    assert client.get('/ja/cards/buy/?p=../../x', follow_redirects=False).headers['location'] == '/ja/cards/'
    r = client.get('/ja/cards/claude-pro', follow_redirects=False)
    assert r.status_code == 301 and r.headers['location'] == '/ja/cards/claude-pro/'
    for path in ('/ja/cards/claude-off/', '/ja/cards/nothing/', '/ja/cards/no-skus/', '/ja/cards/UPPER/'):
        r = client.get(path)
        assert r.status_code == 404 and r.headers.get('x-robots-tag') == 'noindex', path
        if os.path.isfile(os.path.join(shop_pages.dist_dir(), 'ja', '404.html')):
            assert '<html lang="ja"' in r.text
    assert client.get('/xx/cards/claude-pro/').status_code in (404, 307)
    assert client.get('/admin/cards/', follow_redirects=False).headers['location'].endswith('/admin/cards')
    assert client.get('/ja/cards/order/').status_code == 200                       # the static order page
    x = client.get('/sitemap-cards.xml').text
    product_urls = {'https://macyun.top/zh-cn/cards/claude-pro/', 'https://macyun.top/en/cards/claude-pro/'}
    assert sorted(node.text for node in ET.fromstring(x).findall(loc)) == sorted(shop_urls | product_urls)
    assert 'claude-off' not in x and 'no-skus' not in x and 'lastmod' not in x
    assert '<link rel="canonical" href="https://macyun.top/zh-cn/cards/claude-pro/">' in client.get('/zh-tw/cards/claude-pro/').text
    offers = blocks(client.get('/en/cards/claude-pro/').text, 'Product')[0]['offers']
    assert len(offers) == 1 and offers[0]['price'] == '22.00' and offers[0]['availability'].endswith('/PreOrder')
    for path in ('/sitemap-cards.xml', '/en/cards/', '/en/cards/claude-pro/'):
        head = client.head(path)
        assert head.status_code == 200 and head.content == b''


def test_unavailable_shop_build_returns_retryable_status(client, monkeypatch):
    monkeypatch.setattr(shop_pages.SITE, 'config', lambda: (None, None))
    for path in ('/en/cards/', '/en/cards/claude-pro/', '/sitemap-cards.xml'):
        response = client.get(path)
        assert response.status_code == 503 and int(response.headers['retry-after']) > 0


@needs_site
def test_server_render_matches_the_browser_script(db):
    """The back end renders the page template with the same rules as tools/web/rt.js (checked with Node when it is here)."""
    node = shutil.which('node')
    base, cfg = shop_pages.SITE.config()
    c = cfg['langs']['fr']
    tpl = c['tpl']['landing']
    products = [{'slug': 'claude-pro', 'category': 'membership', 'brand': 'Claude', 'name': 'Claude « Pro » & <b>', 'region': '', 'from': 123456, 'state': 'pre', 'badge': 'hot'},
                {'slug': 'steam-us', 'brand': 'Steam', 'name': 'Steam', 'region': 'US', 'from': None, 'state': 'out', 'badge': None}]
    vals = shop_pages.landing_vals(c['L'], products, lambda s: '/fr/cards/%s/' % s)
    py = sitetpl.render(tpl, vals)
    assert 'Claude « Pro » &amp; &lt;b&gt;' in py and shop_pages.money(c['L'], 123456) in py
    if not node:
        pytest.skip('node is not installed')
    tools = os.path.join(os.path.dirname(__file__), '..', '..', 'tools')
    rt = os.path.join(tools, 'web', 'rt.js')
    js = subprocess.run([node, '-e', 'const rt=require(process.argv[1]);const i=JSON.parse(require("fs").readFileSync(0,"utf8"));'
                         'process.stdout.write(rt.render(i.tpl,i.vals,[]))', rt], input=json.dumps({'tpl': tpl, 'vals': vals}),
                        capture_output=True, text=True, check=True).stdout
    assert js == py
    # the tiles: the page script's shopTile (with the page's own money format) gives the same values as the back end
    import sys
    sys.path.insert(0, tools)
    from sitepkg import l10n
    for lang in ('fr', 'zh-CN', 'ru', 'ja'):
        L = cfg['langs'][lang]['L']
        pre = l10n.JS % json.dumps(L, ensure_ascii=False)
        code = ('const rt=require(process.argv[1]);' + pre + ';const P=JSON.parse(require("fs").readFileSync(0,"utf8"));'
                'process.stdout.write(JSON.stringify(P.map((p)=>rt.shopTile(L,p,"/x/"+p.slug+"/",money,fmt))))')
        out = subprocess.run([node, '-e', code, rt], input=json.dumps(products), capture_output=True, text=True, check=True).stdout
        assert json.loads(out) == [shop_pages.tile(L, p, '/x/%s/' % p['slug']) for p in products], lang
