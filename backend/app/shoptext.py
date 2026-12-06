"""A shop product's texts in the ten site languages (CardProductText): looking them up with the fallbacks the pages
use, and writing them from the back office form."""
from . import richtext
from .models import CardProduct, CardProductText

LANGS = ('zh-CN', 'zh-TW', 'en', 'ja', 'ko', 'es', 'fr', 'de', 'pt', 'ru')
REQUIRED = ('zh-CN', 'en')
FIELDS = ('name', 'region', 'intro', 'highlights', 'body', 'howto', 'notes', 'faq', 'seo_title', 'seo_desc')
LIMITS = {'name': 120, 'region': 80, 'seo_title': 120, 'seo_desc': 300}
MAX_TEXT = 20000
OWN_ONLY = ('seo_title', 'seo_desc')     # never borrowed from another language: empty means made from this page's own words


def chain(lang):
    """The languages tried for a page in `lang`: its own, then Simplified Chinese for Traditional Chinese, then English,
    then Simplified Chinese."""
    out = [lang]
    if lang == 'zh-TW':
        out.append('zh-CN')
    out += ['en', 'zh-CN']
    return list(dict.fromkeys(out))


def by_lang(p: CardProduct):
    return {t.lang: t for t in p.texts}


def product_languages(p: CardProduct):
    """Languages with visible product copy, including products created before the language tabs."""
    langs = {t.lang for t in p.texts if any(
        (getattr(t, field) or '').strip() for field in FIELDS if field not in OWN_ONLY)}
    if p.name:
        langs.add('zh-CN')
    if p.name_en:
        langs.add('en')
    return langs


def get(p: CardProduct, field, lang, texts=None):
    """One field for a page in `lang`, from the first language in chain(lang) that has it (search title and description
    only from `lang` itself). Name, region, intro and
    how-to steps also fall back to the product's own Chinese and English columns (products made before the texts)."""
    texts = by_lang(p) if texts is None else texts
    for code in ([lang] if field in OWN_ONLY else chain(lang)):
        t = texts.get(code)
        v = getattr(t, field, None) if t is not None else None
        if v and v.strip():
            return v.strip()
        if field in ('name', 'region', 'intro', 'howto') and code in ('zh-CN', 'en'):
            legacy = getattr(p, field if code == 'zh-CN' else field + '_en')
            if legacy and legacy.strip():
                return legacy.strip()
    return ''


def content(p: CardProduct, lang):
    """Everything the product page shows in `lang` (selling points, description as HTML, steps, notes, questions)."""
    texts = by_lang(p)
    g = lambda f: get(p, f, lang, texts)
    return {'name': g('name'), 'region': g('region'), 'intro': g('intro'),
            'highlights': richtext.lines(g('highlights'), 4), 'body_html': richtext.render(g('body')),
            'howto': richtext.lines(g('howto'), 12), 'notes': richtext.lines(g('notes'), 12), 'faq': richtext.faq(g('faq')),
            'seo_title': g('seo_title'), 'seo_desc': g('seo_desc'), 'body_text': richtext.plain(g('body'), 400)}


def filled(p: CardProduct):
    """Languages with their own name (the back office list shows the ones still missing)."""
    return [t.lang for t in p.texts if (t.name or '').strip()]


def read_form(f):
    """The language tabs of the product form -> ({lang: {field: value}}, error)."""
    out = {}
    legacy = {'zh-CN': '', 'en': '_en'}         # the form before the language tabs: name, name_en, region, region_en …
    for lang in LANGS:
        row = {}
        old = lang in legacy and not any(('t_%s_%s' % (lang, k)) in f for k in FIELDS)
        for k in FIELDS:
            key = (k + legacy[lang]) if old and k in ('name', 'region', 'intro', 'howto') else 't_%s_%s' % (lang, k)
            v = (f.get(key) or '').replace('\r\n', '\n').strip()
            row[k] = v[:LIMITS.get(k, MAX_TEXT)] or None
        out[lang] = row
    if not (out['zh-CN']['name'] and out['en']['name']):
        return None, '请填写中文名称和英文名称（其他语言可以不填，不填时显示英文）'
    return out, None


def write(db, p: CardProduct, rows):
    """Saves the texts of every language and copies Chinese and English into the product's own columns."""
    have = by_lang(p)
    for lang, row in rows.items():
        t = have.get(lang)
        if not any(row.values()):
            if t is not None:
                db.delete(t)
            continue
        if t is None:
            t = CardProductText(lang=lang)
            p.texts.append(t)
        for k, v in row.items():
            setattr(t, k, v)
    zh, en = rows['zh-CN'], rows['en']
    p.name, p.name_en = zh['name'], en['name']
    p.region, p.region_en = zh['region'], en['region']
    p.intro, p.intro_en = zh['intro'], en['intro']
    p.howto, p.howto_en = zh['howto'], en['howto']
