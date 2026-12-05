# Tells search engines which pages are new or changed, so they come and read them sooner than the sitemap alone:
#   IndexNow (Bing, Yandex, Naver, Seznam and others share one endpoint): the key in site.config.json "indexnow_key",
#     whose file site_build.py puts at the site root;
#   Baidu (普通收录 API): the token from 百度搜索资源平台 → 普通收录 → API 提交, in deploy/.env as BAIDU_PUSH_TOKEN.
#     Only the Chinese pages are sent to Baidu, and Baidu allows a limited number a day (it says how many are left).
# Google has no such API for ordinary pages: it reads the sitemap (submit it once in Search Console).
#
# deploy/deploy.sh runs it after a successful release with the pages that changed:
#   python3 tools/push_urls.py --file <release>/static/_srv/changed-urls.txt --env deploy/.env
# By hand, for example after adding shop products:
#   python3 tools/push_urls.py --sitemap https://macyun.top/sitemap-cards.xml --env deploy/.env
#   python3 tools/push_urls.py --url https://macyun.top/zh-cn/cards/claude-pro/
# It never fails a deploy: problems are printed and it exits 0. --dry-run prints what it would send.
import argparse, json, os, re, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'site.config.json'), encoding='utf-8'))
DOMAIN = CFG['domain'].rstrip('/')
HOST = urllib.parse.urlsplit(DOMAIN).hostname
BAIDU_LANGS = ('/zh-cn/', '/zh-tw/')
TIMEOUT = 20


def env_file(path):
    out = {}
    if path and os.path.isfile(path):
        for line in open(path, encoding='utf-8'):
            m = re.match(r'\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$', line)
            if m and not line.lstrip().startswith('#'):
                out[m.group(1)] = m.group(2).strip('"\'')
    return out


def sitemap_urls(where):
    """The addresses in a sitemap, from its https:// address or a file (dist/sitemap.xml)."""
    if os.path.isfile(where):
        text = open(where, encoding='utf-8').read()
    else:
        with urllib.request.urlopen(where, timeout=TIMEOUT) as r:
            text = r.read().decode('utf-8')
    return re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', text)


def post(url, body, ctype):
    req = urllib.request.Request(url, data=body, method='POST', headers={'Content-Type': ctype, 'User-Agent': 'macyun-push/1'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read().decode('utf-8', 'replace')[:300]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:300]


def indexnow(urls, key, dry):
    for i in range(0, len(urls), 10000):
        batch = urls[i:i + 10000]
        body = {'host': HOST, 'key': key, 'keyLocation': '%s/%s.txt' % (DOMAIN, key), 'urlList': batch}
        if dry:
            print('IndexNow: would send %d addresses' % len(batch))
            continue
        status, text = post('https://api.indexnow.org/indexnow', json.dumps(body).encode('utf-8'), 'application/json; charset=utf-8')
        # 200 accepted, 202 accepted (key check pending), 403 key not found yet, 422 addresses not on this host, 429 too many
        print('IndexNow: %d addresses -> HTTP %d %s' % (len(batch), status, text.strip()))


def baidu(urls, token, dry):
    urls = [u for u in urls if any(d in u for d in BAIDU_LANGS)]
    if not urls:
        return
    for i in range(0, len(urls), 2000):
        batch = urls[i:i + 2000]
        if dry:
            print('Baidu: would send %d addresses' % len(batch))
            continue
        api = 'http://data.zz.baidu.com/urls?' + urllib.parse.urlencode({'site': DOMAIN, 'token': token})
        status, text = post(api, '\n'.join(batch).encode('utf-8'), 'text/plain')
        print('Baidu: %d addresses -> HTTP %d %s' % (len(batch), status, text.strip()))
        try:
            if json.loads(text).get('remain') == 0:      # today's quota is used up; the rest waits for the sitemap
                break
        except ValueError:
            pass


def main():
    ap = argparse.ArgumentParser(description='Send new or changed page addresses to IndexNow and Baidu.')
    ap.add_argument('--file', help='a text file with one address per line')
    ap.add_argument('--sitemap', action='append', default=[], help='every address in this sitemap')
    ap.add_argument('--url', action='append', default=[], help='one address (repeatable)')
    ap.add_argument('--env', help='deploy/.env, for BAIDU_PUSH_TOKEN')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    urls = list(a.url)
    if a.file and os.path.isfile(a.file):
        urls += [l.strip() for l in open(a.file, encoding='utf-8') if l.strip()]
    for s in a.sitemap:
        try:
            urls += sitemap_urls(s)
        except Exception as e:
            print('could not read %s: %s' % (s, e))
    urls = [u for u in dict.fromkeys(urls) if u.startswith(DOMAIN + '/')]
    if not urls:
        print('push: nothing to send')
        return
    env = dict(env_file(a.env), **{k: v for k, v in os.environ.items() if k == 'BAIDU_PUSH_TOKEN'})
    key = (CFG.get('indexnow_key') or '').strip()
    try:
        if key:
            indexnow(urls, key, a.dry_run)
        if env.get('BAIDU_PUSH_TOKEN'):
            baidu(urls, env['BAIDU_PUSH_TOKEN'], a.dry_run)
        else:
            print('Baidu: BAIDU_PUSH_TOKEN is not set, skipped')
    except Exception as e:          # a search engine being slow or down must never stop a release
        print('push: %s' % e)


if __name__ == '__main__':
    main()
    sys.exit(0)
