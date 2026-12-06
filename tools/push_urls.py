# Tells search engines which pages are new or changed, so they come and read them sooner than the sitemap alone:
#   IndexNow (Bing, Yandex, Naver, Seznam and others share one endpoint): the key in site.config.json "indexnow_key",
#     whose file site_build.py puts at the site root;
#   Baidu (普通收录 API): its issued URL in BAIDU_PUSH_URL or the legacy BAIDU_PUSH_TOKEN in deploy/.env.
#     Only the Chinese pages are sent to Baidu, and Baidu allows a limited number a day (it says how many are left).
# Google has no such API for ordinary pages: it reads the sitemap (submit it once in Search Console).
#
# deploy/deploy.sh runs it after a successful release with the pages that changed:
#   python3 tools/push_urls.py --file <release>/static/_srv/changed-urls.txt --env deploy/.env
# By hand, for example after adding shop products:
#   python3 tools/push_urls.py --sitemap https://macyun.top/sitemap-cards.xml --env deploy/.env
#   python3 tools/push_urls.py --url https://macyun.top/zh-cn/cards/claude-pro/
# It never fails a deploy: problems are printed and it exits 0. --dry-run prints what it would send.
import argparse, http.client, json, os, re, sys, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'site.config.json'), encoding='utf-8'))
DOMAIN = CFG['domain'].rstrip('/')
HOST = urllib.parse.urlsplit(DOMAIN).hostname
BAIDU_LANGS = ('/zh-cn/', '/zh-tw/')
TIMEOUT = 20
BAIDU_HELP = '可登录百度搜索资源平台的「普通收录」核对本站配额，手动提交剩余的中文页面。'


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
        root = ET.parse(where).getroot()
    else:
        with urllib.request.urlopen(where, timeout=TIMEOUT) as r:
            root = ET.parse(r).getroot()
    if root.tag.rsplit('}', 1)[-1] != 'urlset':
        raise ValueError('expected a URL sitemap; for a sitemap index, pass each child sitemap with --sitemap')
    return [loc.text.strip() for loc in root.findall('{*}url/{*}loc') if loc.text and loc.text.strip()]


def post(url, body, ctype):
    req = urllib.request.Request(url, data=body, method='POST', headers={'Content-Type': ctype, 'User-Agent': 'macyun-push/1'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(65536).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read(65536).decode('utf-8', 'replace')


def indexnow(urls, key, dry):
    for i in range(0, len(urls), 10000):
        batch = urls[i:i + 10000]
        body = {'host': HOST, 'key': key, 'keyLocation': '%s/%s.txt' % (DOMAIN, key), 'urlList': batch}
        if dry:
            print('IndexNow: would send %d addresses' % len(batch))
            continue
        status, text = post('https://api.indexnow.org/indexnow', json.dumps(body).encode('utf-8'), 'application/json; charset=utf-8')
        # 200 accepted, 202 accepted (key check pending), 403 key not found yet, 422 addresses not on this host, 429 too many
        print('IndexNow: %d addresses -> HTTP %d %s' % (len(batch), status, text[:300].strip()))
        if status not in (200, 202):
            break


def baidu_endpoint(env):
    endpoint = env.get('BAIDU_PUSH_URL', '').strip()
    if endpoint:
        u = urllib.parse.urlsplit(endpoint)
        params = urllib.parse.parse_qs(u.query)
        if (u.scheme not in ('http', 'https') or not (u.hostname or '').endswith('.baidu.com')
                or u.username is not None or u.password is not None or u.fragment or u.path != '/urls'
                or params.get('site') != [DOMAIN] or len(params.get('token', [])) != 1):
            raise ValueError('Use the submission URL for this site issued by Baidu.')
        return endpoint
    if env.get('BAIDU_PUSH_TOKEN'):
        # Older Baidu accounts provide an HTTP API URL. Use an account-issued HTTPS URL when available.
        return 'http://data.zz.baidu.com/urls?' + urllib.parse.urlencode({'site': DOMAIN, 'token': env['BAIDU_PUSH_TOKEN']})
    return None


def baidu(urls, api, dry):
    urls = [u for u in urls if urllib.parse.urlsplit(u).path.startswith(BAIDU_LANGS)]
    if not urls:
        return
    if dry:
        print('Baidu: would send up to %d addresses, subject to the daily quota' % len(urls))
        return
    # Discover this site's remaining allowance from the first accepted URL, then use it to size each batch.
    i, quota = 0, 1
    while i < len(urls) and quota > 0:
        batch = urls[i:i + min(quota, 2000)]
        status, text = post(api, '\n'.join(batch).encode('utf-8'), 'text/plain')
        try:
            result = json.loads(text)
        except ValueError:
            result = None
        if status != 200 or not isinstance(result, dict) or type(result.get('success')) is not int:
            print('Baidu: HTTP %d, acceptance unconfirmed. %s' % (status, BAIDU_HELP))
            return
        accepted = result['success']
        print('Baidu: %d of %d accepted' % (accepted, len(batch)))
        if accepted != len(batch):
            print(BAIDU_HELP)
            return
        i += len(batch)
        remaining = result.get('remain')
        quota = remaining if type(remaining) is int else 1
    if i < len(urls):
        print('Baidu: %d addresses remain after today\'s quota. %s' % (len(urls) - i, BAIDU_HELP))


def main():
    ap = argparse.ArgumentParser(description='Send new or changed page addresses to IndexNow and Baidu.')
    ap.add_argument('--file', help='a text file with one address per line')
    ap.add_argument('--sitemap', action='append', default=[], help='every address in this sitemap')
    ap.add_argument('--url', action='append', default=[], help='one address (repeatable)')
    ap.add_argument('--env', help='deploy/.env, for BAIDU_PUSH_URL or BAIDU_PUSH_TOKEN')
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
    env = dict(env_file(a.env), **{k: v for k, v in os.environ.items() if k in ('BAIDU_PUSH_TOKEN', 'BAIDU_PUSH_URL')})
    key = (CFG.get('indexnow_key') or '').strip()
    try:
        if key:
            indexnow(urls, key, a.dry_run)
    except (OSError, http.client.HTTPException) as e:
        print('IndexNow: could not submit (%s). Check the public key file and retry the changed URL list.' % type(e).__name__)
    try:
        endpoint = baidu_endpoint(env)
        if endpoint:
            baidu(urls, endpoint, a.dry_run)
        else:
            print('Baidu: API credentials are not configured. %s' % BAIDU_HELP)
    except (ValueError, OSError, http.client.HTTPException) as e:
        # Some transport errors contain the complete API URL and its secret token.
        print('Baidu: could not submit (%s). %s' % (type(e).__name__, BAIDU_HELP))


if __name__ == '__main__':
    main()
    sys.exit(0)
