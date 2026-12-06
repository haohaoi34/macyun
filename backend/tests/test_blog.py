"""The blog (tools/sitepkg/blog.py): the Markdown the articles are written in, what is published when, and the built pages
(addresses, language versions, structured data, the footer link only where there are articles, the sitemap and feed)."""
import datetime
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

from app import shop_pages

TOOLS = os.path.join(os.path.dirname(__file__), '..', '..', 'tools')
sys.path.insert(0, os.path.abspath(TOOLS))
from sitepkg import blog  # noqa: E402

needs_site = pytest.mark.skipif(shop_pages.dist_dir() is None, reason='the website is not built (tools/site_build.py)')


def convert(md):
    post = blog.Post('x', 'zh-CN', '/tmp/x/zh-CN.md')
    return blog.convert(md, post), post


def test_markdown_blocks_and_escaping():
    html, post = convert('## 第一节\n正文**加粗**和 `<code>`。\n第二行。\n\n- 一\n- 二\n  1. 子项\n\n'
                         '| A | B |\n|---|--:|\n| 1 | 2 |\n\n```bash\necho "<x>"\n```\n\n> 提醒\n\n<script>alert(1)</script>\n\n## Second part\ntext')
    assert '<h2 id="section-1">第一节</h2>' in html and '<h2 id="second-part">Second part</h2>' in html
    assert '<p>正文<strong>加粗</strong>和 <code>&lt;code&gt;</code>。第二行。</p>' in html     # Chinese lines join without a space
    assert '<ul><li>一</li><li>二<ol><li>子项</li></ol></li></ul>' in html
    assert '<td style="text-align: right">2</td>' in html and 'echo &quot;' not in html and 'echo "&lt;x&gt;"' in html
    assert '<blockquote><p>提醒</p></blockquote>' in html
    assert '<script>' not in html and '&lt;script&gt;' in html                                   # no HTML: shown as written
    assert post.toc == [('section-1', '第一节'), ('second-part', 'Second part')] and not post.errors


def test_markdown_links_faq_and_mistakes():
    html, post = convert('[外链](https://example.com) [分类](blog:mac)\n\n[[cta:mini]]\n\n'
                         '## 常见问题 {faq}\n### 能连吗？\n可以，见[Mac mini](page:MacMini)和[另一篇](post:other)。')
    assert '@@PAGE:MacMini@@' in html and '@@POST:other@@' in html and '@@CTA:mini@@' in html and '@@BLOG:mac@@' in html
    assert 'href="https://example.com" rel="noopener"' in html
    assert post.faq == [{'q': '能连吗？', 'a': '可以，见Mac mini和另一篇。'}] and post.posts == {'other'} and post.cta
    _, bad = convert('# 一级标题\n[x](ftp://example.com/file)\n[y](page:Nope)\n![](missing.png)\n[[cta:boat]]')
    assert len(bad.errors) == 5


def write_post(root, slug, lang, **meta):
    os.makedirs(os.path.join(root, slug), exist_ok=True)
    fields = {'title': 'A title for ' + slug, 'description': 'A description long enough to be shown in search results, written for the article called ' + slug + '.',
              'date': '2026-12-01', 'category': 'mac'}
    fields.update(meta)
    with open(os.path.join(root, slug, lang + '.md'), 'w', encoding='utf-8') as f:
        f.write('---\n%s\n---\nSome text.\n' % '\n'.join('%s: %s' % kv for kv in fields.items()))


def test_author_details(tmp_path, monkeypatch):
    monkeypatch.setattr(blog, 'ROOT', str(tmp_path))
    write_post(tmp_path, 'by', 'en', author='Li Lei', author_url='https://github.com/lilei', author_bio='Builds iOS apps.')
    site = blog.Blog(today=datetime.date(2026, 12, 5))
    post = site.get('en', 'by')
    assert not post.errors and post.author_url == 'https://github.com/lilei'
    html = blog.article(site, post, lambda k: {'blog.about.author': 'About the author', 'blog.about.org': 'Who we are.'}.get(k, k))
    box = re.search(r'<aside class="bp-about" id="about-author">.*?</aside>', html).group(0)
    assert '<a href="https://github.com/lilei" rel="author noopener">Li Lei</a>' in box and 'Builds iOS apps.' in box and 'Who we are.' in box
    assert '<a class="bp-by" href="#about-author">Li Lei</a>' in html
    write_post(tmp_path, 'bad', 'en', author_url='http://example.com', author_bio='No name.')
    bad = blog.read('bad', 'en', os.path.join(tmp_path, 'bad', 'en.md'))
    assert len(bad.errors) == 2                     # a bio or address needs a name, and the address must be https


def test_drafts_and_dates(tmp_path, monkeypatch):
    monkeypatch.setattr(blog, 'ROOT', str(tmp_path))
    write_post(tmp_path, 'live', 'en')
    write_post(tmp_path, 'live', 'ru', date='2026-12-02')
    write_post(tmp_path, 'draft', 'en', draft='true', date='2026-12-03')
    write_post(tmp_path, 'later', 'en', date='2027-01-10', category='claude')
    today = datetime.date(2026, 12, 5)
    live = blog.Blog(today=today)
    assert [p.slug for p in live.posts['en']] == ['live'] and live.langs() == ['en', 'ru']
    assert set(live.versions('live')) == {'en', 'ru'} and live.categories('en') == ['mac']
    assert live.routes('en') == ['blog/', 'blog/mac/', 'blog/live/']
    preview = blog.Blog(preview=True, today=today)
    assert [p.slug for p in preview.posts['en']] == ['later', 'draft', 'live']        # newest first
    write_post(tmp_path, 'Bad Name', 'en')
    write_post(tmp_path, 'broken', 'en', category='boats')
    with pytest.raises(blog.BlogError) as err:
        blog.Blog(today=today)
    assert 'Bad Name' in str(err.value) and 'category must be one of' in str(err.value)


@needs_site
def test_built_blog_pages():
    dist = shop_pages.dist_dir()
    slug = 'remote-access-mac-from-windows'
    page = open(os.path.join(dist, 'zh-cn', 'blog', slug, 'index.html'), encoding='utf-8').read()
    alts = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', page))
    assert alts['en'].endswith('/en/blog/%s/' % slug) and alts['x-default'] == alts['en'] and 'ja' not in alts
    types = [json.loads(b)['@type'] for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, flags=re.S)]
    assert types == ['BlogPosting', 'FAQPage', 'BreadcrumbList']
    assert 'class="blog-toc"' in page and 'class="blog-cta"' in page and len(re.findall(r'<h1[ >]', page)) == 1
    # the byline leads to who wrote it and who we are
    assert 'href="#about-author"' in page and '<aside class="bp-about" id="about-author">' in page and 'MacYun LLC' in page
    # the footer links to the blog only in languages that have articles; their home pages show the latest ones
    home_zh = open(os.path.join(dist, 'zh-cn', 'index.html'), encoding='utf-8').read()
    home_ja = open(os.path.join(dist, 'ja', 'index.html'), encoding='utf-8').read()
    assert 'href="/zh-cn/blog/" data-blog-link' in home_zh and 'blog-band' in home_zh
    assert 'data-blog-link' not in home_ja and 'blog-band' not in home_ja and not os.path.exists(os.path.join(dist, 'ja', 'blog'))
    sitemap = open(os.path.join(dist, 'sitemap.xml'), encoding='utf-8').read()
    assert '/ru/blog/%s/</loc>' % slug in sitemap and '/zh-cn/blog/</loc>' in sitemap
    feed = ET.parse(os.path.join(dist, 'en', 'blog', 'feed.xml')).getroot()
    assert any(i.find('link').text.endswith('/en/blog/%s/' % slug) for i in feed.findall('channel/item'))
