"""The website's page templates rendered on the server: the same rules as tools/web/rt.js render(), so a page the back
end serves looks exactly like the page the browser script draws a moment later ({{holes}} escaped, {{{holes}}} as
they are, <sc-for list="{{x}}" as="y">, <sc-if value="{{x}}">, boolean disabled/checked/hidden, onX handlers).
Values follow JavaScript: true/false print as "true"/"false", None as nothing, an empty list counts as true."""
import re

_TAG = re.compile(r'<sc-for\s+list="\{\{\s*([\w.]+)\s*\}\}"\s+as="(\w+)"[^>]*>|</sc-for>|<sc-if\s+value="\{\{\s*([\w.]+)\s*\}\}"[^>]*>|</sc-if>')
_ON = re.compile(r'\son([A-Za-z]+)="\{\{\s*([\w.]+)\s*\}\}"')
_BOOL = re.compile(r'\s(disabled|checked|hidden)="\{\{\s*([\w.]+)\s*\}\}"')
_RAW = re.compile(r'\{\{\{\s*([\w.]+)\s*\}\}\}')
_HOLE = re.compile(r'\{\{\s*([\w.]+)\s*\}\}')
_ESC = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}
_cache = {}


def _text(v):
    if v is None:
        return ''
    if v is True:
        return 'true'
    if v is False:
        return 'false'
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def esc(v):
    return re.sub(r'[&<>"]', lambda m: _ESC[m.group(0)], _text(v))


def truthy(v):
    if v is None or v is False:
        return False
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v != 0
    if isinstance(v, str):
        return v != ''
    return True                        # lists and objects, even empty ones, like JavaScript


def get(scope, path):
    parts = path.split('.')
    v = None
    for s in reversed(scope):
        if isinstance(s, dict) and parts[0] in s:
            v = s[parts[0]]
            break
    for p in parts[1:]:
        if v is None:
            break
        v = v.get(p) if isinstance(v, dict) else None
    return v


def parse(tpl):
    if tpl in _cache:
        return _cache[tpl]
    top = {'kids': []}
    stack, last = [top], 0
    for m in _TAG.finditer(tpl):
        cur = stack[-1]
        if m.start() > last:
            cur['kids'].append({'text': tpl[last:m.start()]})
        last = m.end()
        if m.group(0)[1] == '/':
            stack.pop()
            continue
        node = {'list': m.group(1), 'as': m.group(2), 'kids': []} if m.group(1) else {'cond': m.group(3), 'kids': []}
        cur['kids'].append(node)
        stack.append(node)
    if last < len(tpl):
        top['kids'].append({'text': tpl[last:]})
    if len(_cache) < 64:
        _cache[tpl] = top
    return top


def _fill(s, scope, n):
    def on(m):
        n[0] += 1
        return ' data-on-%s="%d"' % (m.group(1).lower(), n[0] - 1)
    s = _ON.sub(on, s)
    s = _BOOL.sub(lambda m: (' ' + m.group(1)) if truthy(get(scope, m.group(2))) else '', s)
    s = _RAW.sub(lambda m: _text(get(scope, m.group(1))), s)
    return _HOLE.sub(lambda m: esc(get(scope, m.group(1))), s)


def _out(node, scope, n):
    out = []
    for k in node['kids']:
        if 'text' in k:
            out.append(_fill(k['text'], scope, n))
        elif 'list' in k:
            for item in get(scope, k['list']) or []:
                out.append(_out(k, scope + [{k['as']: item}], n))
        elif truthy(get(scope, k['cond'])):
            out.append(_out(k, scope, n))
    return ''.join(out)


def render(tpl, vals):
    return _out(parse(tpl), [vals], [0])
