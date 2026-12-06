# Checks every language file against the Chinese source: nothing missing, placeholders and markup intact.
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sitepkg import l10n, i18n, blog
BLOG_LANGS = blog.languages()      # languages with articles: the only ones the blog's own words are needed in
PH = re.compile(r'\{\{[\w.]+\}\}|\{\w+\}|<a \w+>|</a>|<hi>|</hi>|<mono>|</mono>|\[[^\]]*\]|\$\{usd\}')
def marks(t, brackets=True):
    out = sorted(m.replace('${usd}', '{usd}') for m in PH.findall(t) if brackets or not m.startswith('['))
    return out
src_keys = l10n._read(os.path.join(l10n.DIR, 'zh-CN.tsv'))
seg = l10n._read(os.path.join(l10n.DIR, 'master.tsv'))
retired = set()
txt = open(os.path.join(l10n.DIR, 'master.tsv'), encoding='utf-8').read()
if '# retired' in txt:
    retired = {ln.split(' ')[0] for ln in txt.split('# retired')[1].strip().split('\n')}
seg = {k: v for k, v in seg.items() if k not in retired}
legal = l10n._read(os.path.join(l10n.DIR, 'master.legal.tsv'))
txt = open(os.path.join(l10n.DIR, 'master.legal.tsv'), encoding='utf-8').read()
if '# retired' in txt:
    gone = {ln.split(' ')[0] for ln in txt.split('# retired')[1].strip().split('\n')}
    legal = {k: v for k, v in legal.items() if k not in gone}
ok = True
for lang in (sys.argv[1:] or i18n.CODES[1:]):
    path = os.path.join(l10n.DIR, lang + '.tsv')
    if not os.path.exists(path):
        print(lang, 'no file'); continue
    d = l10n._read(path)
    want = dict(seg); want.update(src_keys)
    if os.path.exists(os.path.join(l10n.DIR, lang + '.legal.tsv')):
        d.update(l10n._read(os.path.join(l10n.DIR, lang + '.legal.tsv'))); want.update(legal)
    problems = []
    for k, zh in want.items():
        if k not in d and re.match(r'@meta\.\w+\.kw$', k):
            continue        # a search keyword list is optional: only the languages we wrote one for have it
        if k not in d and k.startswith('@blog.') and lang not in BLOG_LANGS:
            continue
        if k not in d:
            problems.append('missing %s  %s' % (k, zh[:30])); continue
        a, b = set(marks(zh, False)), set(marks(d[k], False))
        if k in ('@order.off', '@blog.date'):      # blog.date: each language orders day, month and year its own way
            a = b
        if a != b:
            problems.append('markers differ %s: %s vs %s' % (k, a, b))
        if len(re.findall(r'\[[^\]]*\]', zh)) != len(re.findall(r'\[[^\]]*\]', d[k])):
            problems.append('bracket count differs %s' % k)
        brands = d[k].replace('UU远程', '').replace('向日葵', '')   # app names people search for in Chinese
        if lang not in ('zh-TW', 'ja') and re.search('[　-〿一-鿿＀-￯]', brands) and k not in ('@banner', '@banner_yes', '@banner_no'):
            problems.append('CJK left in %s: %s' % (k, d[k][:40]))
    extra = [k for k in d if k not in want]
    print(lang, len(d), 'strings;', len(problems), 'problems;', ('unknown keys: ' + ' '.join(extra)) if extra else '')
    for p in problems[:40]:
        print('   ', p)
    ok = ok and not problems
sys.exit(0 if ok else 1)
