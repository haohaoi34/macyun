# The blog. Each article is a folder under content/blog/, named by its address, with one Markdown file per language
# and its pictures beside them:
#
#   content/blog/remote-access-mac-from-windows/zh-CN.md   ->  /zh-cn/blog/remote-access-mac-from-windows/
#   content/blog/remote-access-mac-from-windows/en.md      ->  /en/blog/remote-access-mac-from-windows/
#   content/blog/remote-access-mac-from-windows/cover.jpg
#
# A file starts with its details between two lines of ---, then the article in Markdown (see content/blog/README.md).
# Languages of one article share its address, so search engines see them as one article in several languages (hreflang).
# The blog exists in a language once that language has an article; its pages, the footer link and the "latest
# articles" bands on the home, Mac and Claude pages appear there and nowhere else.
#
# This module reads and checks the articles and writes the HTML of the blog's own content. Addresses inside it are
# tokens (@@PAGE:MacMini@@, @@POST:slug@@, @@BLOG:mac@@, @@ASSET:/assets/…@@) that site_build.py turns into links
# for the page they are on, so the same HTML works on the live site and in the preview.
import datetime, html as H, os, re
from . import i18n

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'content', 'blog')
CATEGORIES = ('mac', 'claude')
CTA_PAGES = {'mini': 'MacMini', 'studio': 'MacStudio', 'hosting': 'Hosting', 'claude': 'Cards'}
CATEGORY_CTA = {'mac': 'mini', 'claude': 'claude'}       # the product box at the end of an article that has none of its own
RESERVED = set(CATEGORIES) | {'page', 'feed', 'feed.xml', 'tag', 'tags', 'author'}
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
FIELDS = ('title', 'description', 'date', 'category', 'updated', 'seo_title', 'keywords', 'author', 'author_url', 'author_bio',
          'cover', 'cover_alt', 'draft')
PER_PAGE = 20
CJK = re.compile('[぀-ヿ㐀-鿿가-힯]')
NOSPACE = re.compile('[　-〿぀-ヿ㐀-鿿＀-￯]')   # lines of a paragraph joined without a space (not Korean)
IMAGE_TYPES = ('.jpg', '.jpeg', '.png', '.webp', '.gif')


class BlogError(Exception):
    pass


class Post:
    def __init__(self, slug, lang, path):
        self.slug, self.lang, self.path = slug, lang, path
        self.errors = []
        self.images = []          # file names in the article's folder that the article shows
        self.posts = set()        # other articles it links to (checked once every article is read)
        self.toc, self.faq = [], []
        self.cta = False

    def fail(self, message):
        self.errors.append('%s: %s' % (os.path.relpath(self.path, os.path.dirname(os.path.dirname(ROOT))), message))


def _dirs(lang):
    return i18n.DIR[lang].strip('/')


# ---- reading --------------------------------------------------------------------------------------------------------

def _front(post, text):
    text = text.lstrip('﻿').replace('\r\n', '\n')
    m = re.match(r'---\n(.*?)\n---\n?', text, flags=re.S)
    if not m:
        post.fail('the file must start with its details between two lines of ---')
        return {}, text
    meta = {}
    for n, line in enumerate(m.group(1).split('\n'), 2):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        key, sep, value = line.partition(':')
        key = key.strip()
        if not sep or key not in FIELDS:
            post.fail('line %d: unknown detail "%s" (known: %s)' % (n, key, ', '.join(FIELDS)))
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        meta[key] = value
    return meta, text[m.end():]


def _date(post, meta, key):
    value = meta.get(key, '')
    if not value:
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        post.fail('%s must be a date like 2026-12-05, not "%s"' % (key, value))
        return None


def read(slug, lang, path):
    post = Post(slug, lang, path)
    meta, body = _front(post, open(path, encoding='utf-8').read())
    for key in ('title', 'description', 'date', 'category'):
        if not meta.get(key):
            post.fail('"%s" is required' % key)
    post.title = meta.get('title', '')
    post.seo_title = meta.get('seo_title') or ''
    post.description = meta.get('description', '')
    post.keywords = meta.get('keywords', '')
    post.author = meta.get('author', '')
    post.author_url = meta.get('author_url', '')
    post.author_bio = meta.get('author_bio', '')
    if (post.author_url or post.author_bio) and not post.author:
        post.fail('author_url and author_bio describe the author: give "author" too')
    if post.author_url and not re.fullmatch(r'https://[^\s<>"]+', post.author_url):
        post.fail('author_url must be a web address starting with https://, not "%s"' % post.author_url)
    post.category = meta.get('category', '')
    if post.category and post.category not in CATEGORIES:
        post.fail('category must be one of %s, not "%s"' % (', '.join(CATEGORIES), post.category))
    post.date = _date(post, meta, 'date')
    post.updated = _date(post, meta, 'updated') or post.date
    if post.date and post.updated and post.updated < post.date:
        post.fail('updated (%s) is before date (%s)' % (post.updated, post.date))
    post.draft = meta.get('draft', '').lower() in ('true', 'yes', '1')
    post.cover = meta.get('cover', '')
    post.cover_alt = meta.get('cover_alt', '')
    if post.cover:
        _image(post, post.cover, post.cover_alt, 'cover')
    if len(post.description) > 0 and len(post.description) < (40 if CJK.search(post.description) else 70):
        post.fail('the description is too short to be useful in search results')
    post.html = convert(body, post)
    post.words = _words(body)
    return post


def _image(post, name, alt, what='picture'):
    if '/' in name or '\\' in name or not name.lower().endswith(IMAGE_TYPES):
        post.fail('%s "%s": give the name of a .jpg, .png, .webp or .gif file in the article\'s folder' % (what, name))
        return False
    if not os.path.isfile(os.path.join(os.path.dirname(post.path), name)):
        post.fail('%s "%s" is not in the article\'s folder' % (what, name))
        return False
    if not alt.strip():
        post.fail('%s "%s" needs a description of what it shows (alt text)' % (what, name))
    if name not in post.images:
        post.images.append(name)
    return True


def _words(markdown):
    """How long the article reads: Chinese, Japanese and Korean by character, other languages by word."""
    text = re.sub(r'```.*?```', ' ', markdown, flags=re.S)
    cjk = len(CJK.findall(text))
    words = len(re.findall(r'[A-Za-zÀ-ɏЀ-ӿ0-9]+', CJK.sub(' ', text)))
    return cjk, words


def minutes(post):
    cjk, words = post.words
    return max(1, round(cjk / 400 + words / 220))


# ---- Markdown ---------------------------------------------------------------------------------------------------------
# What the articles may use: ## to #### headings, paragraphs, **bold**, *italic*, `code`, [links](…), - and 1. lists
# (one level of nesting), > quotes, ``` code blocks, | tables |, --- rules, pictures on a line of their own, and
# [[cta:mini]] for a product box. No HTML: everything else is shown as written.

def _esc(text):
    return H.escape(text, quote=False)


def _link_target(post, target):
    if target.startswith(('https://', 'http://', 'mailto:')):
        return H.escape(target, quote=True), True
    if target.startswith('#'):
        return H.escape(target, quote=True), False
    kind, _, rest = target.partition(':')
    rest, _, frag = rest.partition('#')
    frag = ('#' + frag) if frag else ''
    if kind == 'page':
        from .pages import PATH
        if rest not in PATH:
            post.fail('link to unknown page "%s" (pages: %s)' % (rest, ', '.join(sorted(PATH))))
            return '#', False
        return '@@PAGE:%s@@%s' % (rest, frag), False
    if kind == 'post':
        post.posts.add(rest)
        return '@@POST:%s@@%s' % (rest, frag), False
    if kind == 'blog':
        if rest and rest not in CATEGORIES:
            post.fail('link to unknown category "%s"' % rest)
        return '@@BLOG:%s@@%s' % (rest, frag), False
    post.fail('link "%s": use https://…, page:MacMini, post:<address>, blog: or blog:mac' % target)
    return '#', False


def inline(text, post):
    keep = []

    def hold(html):
        keep.append(html)
        return '\x00%d\x00' % (len(keep) - 1)
    text = re.sub(r'`([^`\n]+)`', lambda m: hold('<code>%s</code>' % _esc(m.group(1))), text)

    def link(m):
        href, outside = _link_target(post, m.group(2))
        extra = ' rel="noopener"' if outside else ''
        return hold('<a href="%s"%s>%s</a>' % (href, extra, _emphasis(_esc(m.group(1)))))
    text = re.sub(r'(?<!!)\[([^\]\n]+)\]\(([^()\s]+)\)', link, text)
    text = _emphasis(_esc(text))
    return re.sub('\x00(\\d+)\x00', lambda m: keep[int(m.group(1))], text)


def _emphasis(text):
    text = re.sub(r'\*\*(\S(?:.*?\S)?)\*\*', r'<strong>\1</strong>', text)
    return re.sub(r'(?<![\w*])\*(\S(?:.*?\S)?)\*(?![\w*])', r'<em>\1</em>', text)


def _join(lines):
    """Lines of one paragraph: Chinese, Japanese and Korean join without a space, other languages with one."""
    out = ''
    for line in (l.strip() for l in lines):
        if out and not (NOSPACE.match(out[-1]) and NOSPACE.match(line[:1])):
            out += ' '
        out += line
    return out


def _slug(text, n, used):
    plain = re.sub(r'<[^>]+>', '', text)
    s = re.sub(r'[^a-z0-9]+', '-', plain.lower()).strip('-')
    s = s if len(s) >= 3 and not CJK.search(plain) and not re.search('[Ѐ-ӿ]', plain) else 'section-%d' % n
    base, k = s, 2
    while s in used:
        s, k = '%s-%d' % (base, k), k + 1
    used.add(s)
    return s


BLOCK = re.compile(r'(#{1,6}\s|```|>|\|.*\|\s*$|[-*+]\s|\d+[.)]\s|!\[|\[\[cta:|(?:-{3,}|\*{3,})\s*$)')


def _list(lines, i, post):
    """A list starting at lines[i]; items may continue on lines indented by two or more spaces, and hold one nested list."""
    first = re.match(r'( *)([-*+]|\d+[.)])\s+', lines[i])
    indent, ordered = len(first.group(1)), first.group(2)[0].isdigit()
    items = []
    while i < len(lines):
        m = re.match(r'( *)([-*+]|\d+[.)])\s+(.*)', lines[i])
        if m and len(m.group(1)) == indent and m.group(2)[0].isdigit() == ordered:
            items.append([m.group(3)])
            i += 1
            continue
        if m and len(m.group(1)) > indent and items:
            sub, i = _list(lines, i, post)
            items[-1].append(('nested', sub))
            continue
        if lines[i].startswith(' ' * (indent + 2)) and lines[i].strip() and items:
            items[-1].insert(len([x for x in items[-1] if isinstance(x, str)]), lines[i].strip())
            i += 1
            continue
        break
    out = []
    for item in items:
        text = _join([x for x in item if isinstance(x, str)])
        nested = ''.join(x[1] for x in item if not isinstance(x, str))
        out.append('<li>%s%s</li>' % (inline(text, post), nested))
    tag = 'ol' if ordered else 'ul'
    return '<%s>%s</%s>' % (tag, ''.join(out), tag), i


def _cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def convert(markdown, post):
    lines = markdown.replace('\r\n', '\n').replace('\t', '    ').split('\n')
    out, used, i, h2 = [], set(), 0, 0
    faq_open, faq = False, None
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith('```'):
            lang = re.sub(r'[^\w+-]', '', s[3:])
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith('```'):
                j += 1
            if j >= len(lines):
                post.fail('a code block opened with ``` on line %d is never closed' % (i + 1))
            code = '\n'.join(lines[i + 1:j])
            out.append('<pre><code%s>%s</code></pre>' % (' class="language-%s"' % lang if lang else '', _esc(code)))
            i = j + 1
            continue
        m = re.match(r'(#{1,6})\s+(.*?)\s*(\{#([a-z0-9-]+)\})?\s*(\{faq\})?\s*$', s)
        if m:
            level = len(m.group(1))
            if level == 1 or level > 4:
                post.fail('line %d: headings in an article are ## to #### (the title is the #)' % (i + 1))
                level = min(max(level, 2), 4)
            text = inline(m.group(2), post)
            if level == 2:
                h2 += 1
                faq_open = bool(m.group(5))
            hid = m.group(4) or _slug(text, h2 if level == 2 else len(used) + 1, used)
            used.add(hid)
            if level == 2:
                post.toc.append((hid, text))
            if level == 3 and faq_open:
                faq = {'q': H.unescape(re.sub(r'<[^>]+>', '', text)), 'a': []}
                post.faq.append(faq)
            elif level == 2:
                faq = None
            out.append('<h%d id="%s">%s</h%d>' % (level, hid, text, level))
            i += 1
            continue
        if re.match(r'(-{3,}|\*{3,})$', s):
            out.append('<hr>')
            i += 1
            continue
        m = re.match(r'!\[([^\]]*)\]\(([^()\s]+)(?:\s+"([^"]*)")?\)$', s)
        if m:
            alt, name, caption = m.group(1), m.group(2), m.group(3)
            if _image(post, name, alt):
                out.append('<figure>@@IMG:%s\x01%s@@%s</figure>' % (name, H.escape(alt, quote=True),
                                                                 '<figcaption>%s</figcaption>' % inline(caption, post) if caption else ''))
            i += 1
            continue
        m = re.match(r'\[\[cta:(\w+)\]\]$', s)
        if m:
            if m.group(1) not in CTA_PAGES:
                post.fail('[[cta:%s]]: the boxes are %s' % (m.group(1), ', '.join(CTA_PAGES)))
            else:
                out.append('@@CTA:%s@@' % m.group(1))
                post.cta = True
            i += 1
            continue
        if s.startswith('>'):
            quote = []
            while i < len(lines) and lines[i].strip().startswith('>'):
                quote.append(re.sub(r'^\s*>\s?', '', lines[i]))
                i += 1
            paras = re.split(r'\n\s*\n', '\n'.join(quote))
            out.append('<blockquote>%s</blockquote>' % ''.join('<p>%s</p>' % inline(_join(p.split('\n')), post) for p in paras if p.strip()))
            continue
        if s.startswith('|') and i + 1 < len(lines) and re.match(r'\s*\|?\s*:?-{3,}', lines[i + 1]):
            head = _cells(s)
            align = ['right' if c.endswith(':') and not c.startswith(':') else 'center' if c.startswith(':') and c.endswith(':') else ''
                     for c in _cells(lines[i + 1])]
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(_cells(lines[i]))
                i += 1
            st = lambda k: ' style="text-align: %s"' % align[k] if k < len(align) and align[k] else ''
            thead = ''.join('<th scope="col"%s>%s</th>' % (st(k), inline(c, post)) for k, c in enumerate(head))
            tbody = ''.join('<tr>%s</tr>' % ''.join('<td%s>%s</td>' % (st(k), inline(c, post)) for k, c in enumerate(r)) for r in rows)
            out.append('<div class="bp-table"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (thead, tbody))
            continue
        if re.match(r'([-*+]|\d+[.)])\s+', s) and not line.startswith(' '):
            html, i = _list(lines, i, post)
            out.append(html)
            if faq is not None:
                faq['a'].append(html)
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not (para and BLOCK.match(lines[i].strip())):
            para.append(lines[i])
            i += 1
        html = '<p>%s</p>' % inline(_join(para), post)
        out.append(html)
        if faq is not None:
            faq['a'].append(html)
    for f in post.faq:
        text = ' '.join(re.sub(r'<li>', ' ', b) for b in f['a'])
        f['a'] = re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', text))).strip()
        if not f['a']:
            post.fail('the question "%s" has no answer under it' % f['q'])
    return '\n'.join(out)


# ---- the whole blog -------------------------------------------------------------------------------------------------

class Blog:
    """Every article, by language, newest first. Drafts and articles dated in the future are left out of the live
    site (they show in the preview), so an article can be written ahead and appears with the first deploy on its date."""

    def __init__(self, preview=False, today=None):
        self.today = today or datetime.datetime.now(datetime.timezone.utc).date()
        self.posts = {}           # lang -> [Post], newest first
        errors = []
        if os.path.isdir(ROOT):
            for slug in sorted(os.listdir(ROOT)):
                folder = os.path.join(ROOT, slug)
                if not os.path.isdir(folder) or slug.startswith(('.', '_')):
                    continue
                if not SLUG.match(slug) or slug in RESERVED:
                    errors.append('content/blog/%s: the folder name is the address: lowercase letters, digits and -, not %s' % (
                        slug, ', '.join(sorted(RESERVED))))
                    continue
                for f in sorted(os.listdir(folder)):
                    if not f.endswith('.md'):
                        continue
                    lang = f[:-3]
                    if lang not in i18n.CODES:
                        errors.append('content/blog/%s/%s: name the file after its language (%s)' % (slug, f, ', '.join(c + '.md' for c in i18n.CODES)))
                        continue
                    post = read(slug, lang, os.path.join(folder, f))
                    errors += post.errors
                    if post.errors or (not preview and (post.draft or (post.date and post.date > self.today))):
                        continue
                    self.posts.setdefault(lang, []).append(post)
        for lang, posts in self.posts.items():
            posts.sort(key=lambda p: (p.date, p.slug), reverse=True)
            have = {p.slug for p in posts}
            for p in posts:
                for other in sorted(p.posts - have):
                    errors.append('content/blog/%s/%s.md: links to post:%s, which has no %s version (yet)' % (p.slug, lang, other, lang))
        if errors:
            raise BlogError('\n  '.join(['blog:'] + errors))

    def langs(self):
        return [c for c in i18n.CODES if self.posts.get(c)]

    def get(self, lang, slug):
        return next((p for p in self.posts.get(lang, []) if p.slug == slug), None)

    def versions(self, slug):
        """lang -> the article in that language."""
        return {c: p for c in self.langs() for p in self.posts[c] if p.slug == slug}

    def in_category(self, lang, category):
        return [p for p in self.posts.get(lang, []) if category is None or p.category == category]

    def categories(self, lang):
        return [c for c in CATEGORIES if self.in_category(lang, c)]

    def listing_paths(self, lang, category=None):
        """The addresses of a listing (the blog's front page or a category), one per page of PER_PAGE articles."""
        base = 'blog/' + (category + '/' if category else '')
        n = max(1, -(-len(self.in_category(lang, category)) // PER_PAGE))
        return [base] + ['%spage/%d/' % (base, k) for k in range(2, n + 1)]

    def routes(self, lang):
        """Every blog address in a language, relative to the language's folder (for the language menu)."""
        if not self.posts.get(lang):
            return []
        out = self.listing_paths(lang)
        for c in self.categories(lang):
            out += self.listing_paths(lang, c)
        return out + ['blog/%s/' % p.slug for p in self.posts[lang]]

    def related(self, post, n=3):
        """Other articles to read next: the same category first, newest first."""
        same = [p for p in self.posts[post.lang] if p is not post and p.category == post.category]
        rest = [p for p in self.posts[post.lang] if p is not post and p.category != post.category]
        return (same + rest)[:n]


def languages():
    """Languages that have at least one article file (drafts included): the ones the blog's own words are needed in."""
    out = set()
    if os.path.isdir(ROOT):
        for slug in os.listdir(ROOT):
            folder = os.path.join(ROOT, slug)
            if os.path.isdir(folder):
                out |= {f[:-3] for f in os.listdir(folder) if f.endswith('.md') and f[:-3] in i18n.CODES}
    return out


# ---- formatting -----------------------------------------------------------------------------------------------------

def fmt_date(d, key):
    """A date in the language's own way: blog.date is the pattern ({y} {m} {d} {month}), blog.months the month names."""
    months = [m.strip() for m in key('blog.months').split(',')] if '{month}' in key('blog.date') else []
    return key('blog.date').format(y=d.year, m=d.month, d=d.day, month=months[d.month - 1] if months else d.month)


def card(post, key, level=2):
    """One article in a list: its category, title, the description and the date."""
    e = lambda t: _esc(t).replace('{', '&#123;')
    return ('<li><a class="bc" href="@@POST:%s@@"><span class="bc-cat">%s</span><h%d class="bc-t">%s</h%d>'
            '<span class="bc-d">%s</span><span class="bc-m"><time datetime="%s">%s</time><span>%s</span></span></a></li>') % (
        post.slug, e(key('blog.cat.' + post.category)), level, e(post.title), level, e(post.description),
        post.date.isoformat(), e(fmt_date(post.date, key)), e(key('blog.minutes').format(n=minutes(post))))


def cta(kind, key):
    return ('<aside class="blog-cta"><p class="blog-cta-t">%s</p><p class="blog-cta-b">%s</p>'
            '<a class="blog-cta-a" href="@@PAGE:%s@@">%s</a></aside>') % (
        _esc(key('blog.cta.%s.title' % kind)), _esc(key('blog.cta.%s.body' % kind)), CTA_PAGES[kind], _esc(key('blog.cta.%s.button' % kind)))


def band(posts, key, title, more):
    """The latest articles at the bottom of a page of the site (home, Mac, Claude)."""
    return ('<section class="blog-band" aria-labelledby="blog-band-h"><div style="@@W@@">'
            '<div class="blog-band-head"><h2 id="blog-band-h">%s</h2><a href="%s">%s</a></div>'
            '<ul class="blog-grid">%s</ul></div></section>') % (_esc(title), more, _esc(key('blog.all_posts')),
                                                                ''.join(card(p, key, 3) for p in posts))


def listing(blog, lang, category, page, key):
    """A page of the blog's front page or of a category: heading, the categories, the articles, the page links."""
    posts = blog.in_category(lang, category)
    count = max(1, -(-len(posts) // PER_PAGE))
    shown = posts[(page - 1) * PER_PAGE:page * PER_PAGE]
    if category:
        h1, lead = key('blog.cat.%s.h1' % category), key('blog.cat.%s.desc' % category)
    else:
        h1, lead = key('blog.nav'), key('blog.lead')
    tabs = [('', key('blog.all'))] + [(c, key('blog.cat.' + c)) for c in blog.categories(lang)]
    tab_html = ''.join('<a href="@@BLOG:%s@@"%s>%s</a>' % (c, ' aria-current="page"' if c == (category or '') else '', _esc(t)) for c, t in tabs)
    pager = ''
    if count > 1:
        links = []
        if page > 1:
            links.append('<a rel="prev" href="@@BLOG:%s|%d@@">%s</a>' % (category or '', page - 1, _esc(key('blog.prev'))))
        links.append('<span>%s</span>' % _esc(key('blog.page').format(n=page)))
        if page < count:
            links.append('<a rel="next" href="@@BLOG:%s|%d@@">%s</a>' % (category or '', page + 1, _esc(key('blog.next'))))
        pager = '<nav class="blog-pager" aria-label="%s">%s</nav>' % (_esc(key('blog.pages_label')), ''.join(links))
    return ('<div class="blog-head" style="@@W@@"><h1>%s</h1><p class="blog-lead">%s</p>'
            '<nav class="blog-tabs" aria-label="%s">%s</nav></div>'
            '<div style="@@W@@; padding-bottom: 104px"><ul class="blog-grid">%s</ul>%s</div>') % (
        _esc(h1), _esc(lead), _esc(key('blog.cats_label')), tab_html, ''.join(card(p, key) for p in shown), pager)


def article(blog, post, key):
    """The article page's own content: heading, details, cover, contents, the text, a product box, what to read next."""
    e = _esc
    meta = ['<span><a class="bp-by" href="#about-author">%s</a></span>' % e(post.author or key('blog.author')),
            '<span>%s</span>' % e(key('blog.published').format(date=fmt_date(post.date, key))).replace(
                e(fmt_date(post.date, key)), '<time datetime="%s">%s</time>' % (post.date.isoformat(), e(fmt_date(post.date, key))))]
    if post.updated != post.date:
        meta.append('<span>%s</span>' % e(key('blog.updated').format(date=fmt_date(post.updated, key))).replace(
            e(fmt_date(post.updated, key)), '<time datetime="%s">%s</time>' % (post.updated.isoformat(), e(fmt_date(post.updated, key)))))
    meta.append('<span>%s</span>' % e(key('blog.minutes').format(n=minutes(post))))
    cover = ''
    if post.cover:
        cover = '<figure class="bp-cover">@@IMG:%s\x01%s\x01eager@@</figure>' % (post.cover, H.escape(post.cover_alt, quote=True))
    toc = ''
    if len(post.toc) >= 3:
        toc = '<nav class="blog-toc" aria-labelledby="blog-toc-h"><p id="blog-toc-h">%s</p><ol>%s</ol></nav>' % (
            e(key('blog.toc')), ''.join('<li><a href="#%s">%s</a></li>' % (hid, re.sub(r'<a [^>]*>|</a>', '', text)) for hid, text in post.toc))
    body = re.sub(r'@@CTA:(\w+)@@', lambda m: cta(m.group(1), key), post.html)
    end = '' if post.cta else cta(CATEGORY_CTA[post.category], key)
    # who wrote it and who we are (Google asks that readers can see who made a page and learn about them)
    if post.author:
        name = e(post.author)
        if post.author_url:
            name = '<a href="%s" rel="author noopener">%s</a>' % (H.escape(post.author_url, quote=True), name)
        who = '<p class="bp-about-h">%s</p><p class="bp-about-n">%s</p>%s<p>%s</p>' % (
            e(key('blog.about.author')), name, ('<p>%s</p>' % e(post.author_bio)) if post.author_bio else '', e(key('blog.about.org')))
    else:
        who = '<p class="bp-about-h">%s</p><p>%s</p>' % (e(key('blog.about.us')), e(key('blog.about.org')))
    end += '<aside class="bp-about" id="about-author">%s<p><a href="@@PAGE:Support@@">%s</a></p></aside>' % (who, e(key('blog.about.contact')))
    more = blog.related(post)
    next_html = ''
    if more:
        next_html = ('<section class="blog-band" aria-labelledby="blog-next-h"><div style="@@W@@"><div class="blog-band-head">'
                     '<h2 id="blog-next-h">%s</h2><a href="@@BLOG:@@">%s</a></div><ul class="blog-grid">%s</ul></div></section>') % (
            e(key('blog.related')), e(key('blog.all_posts')), ''.join(card(p, key, 3) for p in more))
    return ('<article class="blog-post"><header class="bp-head"><p class="bp-cat"><a class="bp-cat-a" href="@@BLOG:%s@@">%s</a></p><h1>%s</h1>'
            '<p class="blog-lead">%s</p><p class="bp-meta">%s</p></header>%s%s<div class="bp">%s%s</div></article>%s') % (
        post.category, e(key('blog.cat.' + post.category)), e(post.title), e(post.description), ''.join(meta), cover, toc, body, end, next_html)


def rss_date(d):
    return datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).strftime('%a, %d %b %Y 00:00:00 +0000')


# The CSS of the blog, added to site.css.
CSS = '''
.blog-head{padding-top:64px;padding-bottom:40px}
.blog-head h1{font-size:clamp(40px,5.4vw,56px);font-weight:600;letter-spacing:-.015em;line-height:1.07}
.blog-lead{margin-top:14px;max-width:680px;font-size:21px;line-height:1.38;color:#6e6e73}
.blog-tabs{margin-top:28px;display:flex;flex-wrap:wrap;gap:0 28px;border-bottom:1px solid #d2d2d7}
.blog-tabs a{display:inline-flex;align-items:center;min-height:44px;font-size:17px;color:#6e6e73;opacity:1}
.blog-tabs a[aria-current]{color:#1d1d1f;font-weight:600;box-shadow:0 2px 0 #1d1d1f}
.blog-grid{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:20px}
.bc{display:flex;flex-direction:column;height:100%;box-sizing:border-box;padding:28px 28px 26px;border-radius:18px;background:#f5f5f7;color:#1d1d1f;transition:background .2s}
.bc:hover{background:#ececf0}
.bc-cat{font-size:12px;font-weight:600;color:#6e6e73}
.bc-t{margin-top:10px;font-size:21px;font-weight:600;line-height:1.24;letter-spacing:-.005em}
.bc-d{margin-top:10px;font-size:15px;line-height:1.47;color:#6e6e73;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.bc-m{margin-top:auto;padding-top:18px;display:flex;flex-wrap:wrap;gap:0 14px;font-size:13px;color:#86868b}
.blog-pager{margin-top:40px;display:flex;align-items:center;justify-content:center;gap:24px;font-size:15px;color:#6e6e73}
.blog-pager a{display:inline-flex;align-items:center;min-height:44px;color:#0066cc;opacity:1}
.blog-band{padding:72px 0 80px;background:#fff}
.blog-band-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 24px;margin-bottom:28px}
.blog-band-head h2{font-size:clamp(28px,3.4vw,40px);font-weight:600;letter-spacing:-.01em;line-height:1.1}
.blog-band-head a{font-size:17px;color:#0066cc}
.blog-post{padding-top:56px}
.bp-head,.bp,.blog-toc,.bp-cover{max-width:720px;margin-left:auto;margin-right:auto;padding-left:22px;padding-right:22px;box-sizing:content-box}
.bp-cat a{font-size:14px;font-weight:600;color:#0066cc;text-decoration:none}
.bp-head h1{margin-top:10px;font-size:clamp(32px,4.6vw,48px);font-weight:600;letter-spacing:-.015em;line-height:1.1}
.bp-meta{margin-top:20px;padding-bottom:28px;border-bottom:1px solid #d2d2d7;display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px;color:#6e6e73}
.bp-cover{margin-top:32px}
.bp-cover img,.bp figure img{display:block;width:100%;height:auto;border-radius:18px}
.blog-toc{margin-top:32px}
.blog-toc p{font-size:14px;font-weight:600;color:#1d1d1f}
.blog-toc ol{margin-top:8px;padding-left:1.3em;list-style:decimal;font-size:15px;line-height:1.5}
.blog-toc li{margin-top:6px}.blog-toc li::marker{color:#86868b}
.blog-toc a{display:inline;min-height:0;color:#0066cc;opacity:1}
.bp{margin-top:36px;padding-bottom:72px;font-size:17px;line-height:1.6;color:#1d1d1f;overflow-wrap:break-word}
html:lang(zh-Hans) .bp,html:lang(zh-Hant) .bp,html:lang(ja) .bp{line-height:1.75}
.bp h2{margin-top:56px;font-size:28px;font-weight:600;line-height:1.18;letter-spacing:-.005em;scroll-margin-top:72px}
.bp h3{margin-top:36px;font-size:21px;font-weight:600;line-height:1.24;scroll-margin-top:72px}
.bp h4{margin-top:28px;font-size:17px;font-weight:600;line-height:1.3}
.bp>:first-child{margin-top:0}
.bp p{margin-top:16px}
.bp ul,.bp ol{margin-top:16px;padding-left:1.4em}
.bp ul{list-style:disc}.bp ol{list-style:decimal}
.bp li{margin-top:8px;padding-left:.2em}.bp li::marker{color:#86868b}
.bp li>ul,.bp li>ol{margin-top:4px}
.bp a{color:#0066cc;text-decoration:underline;text-underline-offset:2px;text-decoration-thickness:1px}
.bp strong{font-weight:600}
.bp blockquote{margin:20px 0 0;padding:2px 0 2px 18px;border-left:3px solid #d2d2d7;color:#424245}
.bp blockquote p:first-child{margin-top:0}
.bp code{font-family:"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;font-size:.88em;background:#f5f5f7;padding:.12em .38em;border-radius:6px}
.bp pre{margin-top:20px;padding:16px 18px;background:#f5f5f7;border-radius:12px;overflow-x:auto;font-size:14px;line-height:1.55}
.bp pre code{background:none;padding:0;font-size:inherit}
.bp-table{margin-top:20px;overflow-x:auto}
.bp table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.47}
.bp th,.bp td{padding:10px 16px 10px 0;border-bottom:1px solid #d2d2d7;text-align:left;vertical-align:top}
.bp th{font-weight:600;white-space:nowrap}
.bp figure{margin-top:28px}
.bp figcaption{margin-top:10px;font-size:14px;line-height:1.43;color:#6e6e73}
.bp hr{margin:40px 0;border:0;border-top:1px solid #d2d2d7}
.blog-cta{margin-top:40px;margin-bottom:8px;padding:28px 32px;border-radius:18px;background:#f5f5f7;font-size:17px;line-height:1.47}
.bp .blog-cta{margin-top:36px}
.bp-meta a{color:inherit;text-decoration:none}.bp-meta a:hover{text-decoration:underline}
.bp-about{margin-top:40px;padding:22px 24px;border-radius:16px;background:#f5f5f7;font-size:15px;line-height:1.5;color:#424245;scroll-margin-top:72px}
.bp .bp-about p{margin-top:6px}
.bp .bp-about .bp-about-h{margin-top:0;font-size:13px;font-weight:600;color:#6e6e73}
.bp .bp-about .bp-about-n{font-weight:600;color:#1d1d1f}
.bp .blog-cta-t,.blog-cta-t{margin-top:0;font-size:21px;font-weight:600;line-height:1.24;color:#1d1d1f}
.bp .blog-cta-b,.blog-cta-b{margin-top:8px;color:#6e6e73}
.blog-cta-a,.bp .blog-cta-a{display:inline-flex;align-items:center;min-height:36px;margin-top:16px;padding:0 18px;border-radius:980px;background:#0071e3;color:#fff;text-decoration:none;font-size:15px}
.blog-cta-a:hover{background:#0077ed}
.blog-post+.blog-band{background:#f5f5f7}
.blog-post+.blog-band .bc{background:#fff}
.blog-post+.blog-band .bc:hover{background:#fbfbfd}
@media(max-width:600px){.blog-head{padding-top:40px}.blog-lead{font-size:19px}.bp{padding-bottom:56px}.bc{padding:22px}.blog-cta{padding:22px}.blog-band{padding:56px 0 64px}.blog-post{padding-top:36px}}
'''
