# Writes hand-made translations into tools/l10n/<lang>.tsv and <lang>.legal.tsv: replaces a key that exists, appends
# the rest under a heading. Also carries over the numbered headings of the terms that moved down by inserted sections.
import os, re, sys
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'l10n')


def _esc(t):
    t = t.replace('\n', ' ')
    if t == '':
        return '\\e'
    if t.startswith(' '):
        t = '\\s' + t[1:]
    if t.endswith(' '):
        t = t[:-1] + '\\s'
    return t


def write(path, entries, heading):
    lines = open(path, encoding='utf-8').read().rstrip('\n').split('\n') if os.path.exists(path) else []
    have = {l.split(' ', 1)[0]: i for i, l in enumerate(lines) if l and not l.startswith('#')}
    add = []
    for k, v in entries.items():
        line = '%s %s' % (k, _esc(v))
        if k in have:
            lines[have[k]] = line
        else:
            add.append(line)
    if add:
        lines += ['', '# ' + heading] + add
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')


def headings(lang):
    """New numbered headings in master.legal.tsv whose title already had a translation under its old number."""
    master = [l.split(' ', 1) for l in open(os.path.join(DIR, 'master.legal.tsv'), encoding='utf-8').read().split('\n') if l and not l.startswith('#')]
    num = re.compile(r'^(\d+)\. (.+)$')
    by_title = {}
    for k, v in master:
        m = num.match(v)
        if m:
            by_title.setdefault(m.group(2), []).append((k, int(m.group(1))))
    tr = {}
    path = os.path.join(DIR, lang + '.legal.tsv')
    for l in open(path, encoding='utf-8').read().split('\n'):
        if l and not l.startswith('#') and ' ' in l:
            k, v = l.split(' ', 1)
            tr[k] = v
    out = {}
    for title, keys in by_title.items():
        for k, n in keys:
            if k in tr:
                continue
            src = next((tr[o] for o, _ in keys if o in tr and num.match(tr[o])), None)
            if src:
                out[k] = num.sub(lambda m: '%d. %s' % (n, m.group(2)), src)
    return out


def apply(lang, seg=None, legal=None, named=None):
    if seg or named:
        e = {}
        e.update({str(k): v for k, v in (seg or {}).items()})
        e.update(named or {})
        write(os.path.join(DIR, lang + '.tsv'), e, 'balance, crypto payments, API (2026-12)')
    lg = dict(legal or {})
    lg.update({k: v for k, v in headings(lang).items() if k not in lg})
    if lg:
        write(os.path.join(DIR, lang + '.legal.tsv'), lg, 'balance, crypto payments, API (2026-12)')
    print(lang, len(seg or {}), 'segments,', len(named or {}), 'named,', len(lg), 'legal')
