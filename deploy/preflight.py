#!/usr/bin/env python3
"""Pre-launch check. Run it on the server before every start:   python3 deploy/preflight.py
It reads deploy/.env, tools/site.config.json and tools/build-report.json (written by tools/site_build.py), checks
the Caddyfile with the same Caddy image that will serve the site, and refuses (exit code 1) while anything that
would break the site, leak data or show placeholder text is still open. Warnings do not stop the launch.
Only the Python standard library is used."""
import argparse, base64, binascii, json, os, re, shutil, subprocess, sys
from ipaddress import ip_network
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, 'deploy', '.env')
CFG = os.path.join(ROOT, 'tools', 'site.config.json')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--directory', help='Validate this versioned site build instead of dist.')
args = parser.parse_args()
DIST = os.path.abspath(args.directory) if args.directory else os.path.join(ROOT, 'dist')
REPORT = DIST + '.build-report.json' if args.directory else os.path.join(ROOT, 'tools', 'build-report.json')
errors, warnings, ok = [], [], []


def fail(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def good(msg):
    ok.append(msg)


def read_env(path):
    out = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


# ---------------------------------------------------------------- deploy/.env
if not os.path.exists(ENV):
    fail('没有 deploy/.env。先执行 cp deploy/.env.example deploy/.env，再按里面的说明填写。')
    env = {}
else:
    env = read_env(ENV)
    mode = os.stat(ENV).st_mode & 0o777
    if os.name == 'posix' and mode & 0o077:
        fail('deploy/.env 其他用户可访问（权限 %o），请执行 chmod 600 deploy/.env。' % mode)

host, alt, url = env.get('SITE_HOST', ''), env.get('SITE_ALT_HOST', ''), env.get('SITE_URL', '')
if env:
    if not host or 'example.com' in host:
        fail('.env 里的 SITE_HOST 还是示例域名，请填正式域名（例如 www.你的域名.com）。')
    if not alt or 'example.com' in alt:
        fail('.env 里的 SITE_ALT_HOST 还是示例域名，请填另一种写法（例如 你的域名.com）。')
    if alt and alt == host:
        fail('SITE_ALT_HOST 不能和 SITE_HOST 相同。')
    u = urlparse(url)
    if u.scheme != 'https' or u.netloc != host or u.path not in ('', '/') or u.query or u.fragment:
        fail('SITE_URL 必须是 https://%s（现在是 %r）。' % (host or 'SITE_HOST', url))
    key = env.get('SECRET_KEY', '')
    if len(key) < 32 or 'change' in key.lower():
        fail('SECRET_KEY 太短或还没生成。生成命令：python3 -c "import secrets; print(secrets.token_urlsafe(48))"')
    try:
        if any(len(base64.b64decode(k.strip(), altchars=b'-_', validate=True)) != 32
               for k in env.get('FERNET_KEY', '').split(',')):
            raise ValueError
    except (ValueError, binascii.Error):
        fail('FERNET_KEY 无效。生成命令见 .env 里的注释；生成后务必另外备份。')
    db_keys = ('POSTGRES_PASSWORD', 'POSTGRES_APP_PASSWORD', 'POSTGRES_MIGRATOR_PASSWORD')
    for k in db_keys:
        if len(env.get(k, '')) < 16:
            fail('%s 至少 16 位。' % k)
    if len({env.get(k) for k in db_keys}) != len(db_keys):
        fail('数据库初始化、迁移与应用账户须使用不同的密码。')
    for k in ('SMTP_HOST', 'SMTP_USER', 'SMTP_PASSWORD', 'SMTP_FROM'):
        if not env.get(k) or 'example.com' in env.get(k, ''):
            fail('发信设置 %s 还没填（验证码、开通通知都靠它）。' % k)
    if not env.get('ADMIN_EMAIL') or 'example.com' in env.get('ADMIN_EMAIL', ''):
        fail('ADMIN_EMAIL 还没填，新订单、预定超时、工单提醒会发不出去。')
    if env.get('DEV_MODE', '0') != '0':
        fail('DEV_MODE 必须是 0（1 会开启「模拟付款」）。')
    if env.get('ADMIN_REQUIRE_2FA', '1') != '1':
        fail('ADMIN_REQUIRE_2FA 必须是 1，后台必须开启两步验证。')
    if env.get('RUN_TASKS', '1') != '1':
        fail('RUN_TASKS 必须是 1。本部署需要后台任务处理订单、续费和通知。')
    if not env.get('ADMIN_ALLOW_IPS'):
        warn('ADMIN_ALLOW_IPS 为空：任何 IP 都能打开后台登录页（仍需密码和两步验证）。有固定办公 IP 的话建议填上。')
    else:
        try:
            for n in env['ADMIN_ALLOW_IPS'].split(','):
                ip_network(n.strip(), strict=False)
        except ValueError:
            fail('ADMIN_ALLOW_IPS 包含无效的地址或 CIDR 网段。')
    rcpt = env.get('BACKUP_AGE_RECIPIENT', '')
    if not rcpt.startswith('age1') or len(rcpt) < 50:
        fail('BACKUP_AGE_RECIPIENT 没填或格式不对：数据库备份必须加密。在你自己的电脑上执行 age-keygen -o macyun-backup.key，'
             '把输出的「Public key: age1…」填进来，私钥文件不要放到服务器上。')
    s3 = [k for k in ('BACKUP_S3_BUCKET', 'BACKUP_S3_ACCESS_KEY', 'BACKUP_S3_SECRET_KEY') if not env.get(k)]
    if not env.get('BACKUP_R2_ACCOUNT_ID') and not env.get('BACKUP_S3_ENDPOINT'):
        s3.insert(0, 'BACKUP_R2_ACCOUNT_ID')
    if s3 and env.get('BACKUP_LOCAL_ONLY') != '1':
        fail('异地备份没有设置（缺 %s）：备份只存在这台服务器上，硬盘坏了或被入侵时会和数据一起丢。'
             '按 .env 里的说明填好 Cloudflare R2；实在暂时没有，才设 BACKUP_LOCAL_ONLY=1 先上线。' % '、'.join(s3))
    elif s3:
        warn('BACKUP_LOCAL_ONLY=1：备份只存在这台服务器上。请尽快设置异地备份。')
    if env.get('SMTP_TLS', 'ssl') not in ('ssl', 'starttls'):
        fail('正式环境的 SMTP_TLS 必须是 ssl 或 starttls。')
    if not errors:
        good('deploy/.env 已填好')

# ---------------------------------------------------------------- tools/site.config.json and the build
cfg = json.load(open(CFG, encoding='utf-8'))
domain = cfg.get('domain', '').rstrip('/')
if host and domain != 'https://' + host:
    fail('tools/site.config.json 的 domain（%s）和 .env 的 SITE_HOST 不一致，应为 https://%s。改好后重新生成网站。' % (domain, host))
biz = cfg.get('business', {})
if env.get('RETENTION_DAYS') and str(biz.get('retention_days')) != env.get('RETENTION_DAYS'):
    fail('条款写的数据保留天数（site.config.json retention_days=%s）和系统实际执行的 RETENTION_DAYS=%s 不一致。'
         % (biz.get('retention_days'), env.get('RETENTION_DAYS')))

if not os.path.exists(REPORT) or not os.path.isdir(DIST):
    fail('还没有生成正式网站。执行：cd tools && python3 site_build.py')
else:
    rep = json.load(open(REPORT, encoding='utf-8'))
    newest = max(os.path.getmtime(p) for p in [CFG] + [os.path.join(ROOT, 'tools', 'l10n', f) for f in os.listdir(os.path.join(ROOT, 'tools', 'l10n'))])
    if os.path.getmtime(REPORT) < newest:
        fail('网站在 site.config.json 或文案修改之后还没重新生成。执行：cd tools && python3 site_build.py')
    if rep.get('preview'):
        fail('dist 不是正式版。执行：cd tools && python3 site_build.py（不要带 --preview）')
    if rep.get('domain_is_placeholder'):
        fail('网站是用示例域名生成的：先改 tools/site.config.json 的 domain，再重新生成。')
    for item in rep.get('business_missing', []):
        fail('网站上还有没填的公司信息：%s（填在 tools/site.config.json 的 business 里，然后重新生成）。' % item)
    for lang, labels in rep.get('unknown_labels', {}).items():
        fail('%s 页面上有无法识别的方括号占位：%s' % (lang, '、'.join(labels)))
    if rep.get('photos_missing'):
        warn('还有 %d 个位置没有实拍照片（%s），会显示浅色底板和线条图标。照片放进 tools/photos/ 后重新生成即可。'
             % (len(rep['photos_missing']), '、'.join(rep['photos_missing'])))
    sitemap = os.path.join(DIST, 'sitemap.xml')
    if host and os.path.exists(sitemap) and ('https://%s/' % host) not in open(sitemap, encoding='utf-8').read():
        fail('dist/sitemap.xml 里不是 https://%s/ 的网址，请重新生成网站。' % host)
    if not errors:
        good('网站文件是正式版，没有占位内容')

prices = os.path.join(ROOT, 'tools', 'prices.json')
try:
    json.load(open(prices, encoding='utf-8'))
except Exception as e:
    fail('tools/prices.json 读不出来：%s' % e)

# ---------------------------------------------------------------- Caddyfile, with the image that will serve it
docker = shutil.which('docker')
if not docker:
    warn('这台机器上没有 docker，跳过 Caddy 配置检查（在服务器上运行时会检查）。')
elif host and alt:
    compose = open(os.path.join(ROOT, 'deploy', 'docker-compose.yml'), encoding='utf-8').read()
    caddy_image = re.search(r'^  caddy:\s*\n    image: (\S+@sha256:[0-9a-f]{64})\s*$', compose, re.MULTILINE)
    if caddy_image is None:
        fail('docker-compose.yml 里的 Caddy 服务必须使用固定镜像摘要。')
    else:
        r = subprocess.run([docker, 'run', '--rm', '-e', 'SITE_HOST=' + host, '-e', 'SITE_ALT_HOST=' + alt,
                            '-v', os.path.join(ROOT, 'deploy', 'Caddyfile') + ':/etc/caddy/Caddyfile:ro', caddy_image.group(1),
                            'caddy', 'validate', '--config', '/etc/caddy/Caddyfile', '--adapter', 'caddyfile'],
                           capture_output=True, text=True, timeout=300)
        if r.returncode == 0:
            good('Caddy 配置检查通过')
        else:
            fail('Caddy 配置检查没通过：\n' + (r.stderr or r.stdout)[-1500:])

# ---------------------------------------------------------------- the server itself
if sys.platform.startswith('linux'):
    ufw = shutil.which('ufw')
    if ufw and os.geteuid() == 0:
        st = subprocess.run([ufw, 'status'], capture_output=True, text=True).stdout
        if 'Status: active' not in st:
            warn('防火墙 ufw 没有开启。运行 deploy/server-setup.sh 会自动开启（只放行 SSH、80、443）。')
    sshd = '/etc/ssh/sshd_config.d/60-minibay.conf'
    if os.path.isdir('/etc/ssh') and not os.path.exists(sshd):
        warn('SSH 还允许密码登录。运行 deploy/server-setup.sh 会在确认你已有密钥后关闭密码登录。')
    if not os.path.exists('/etc/cron.d/macyun-backup'):
        fail('还没有每小时备份的定时任务。运行 deploy/server-setup.sh 会自动加上。')
    for tool in ('age', 'rclone'):
        if not shutil.which(tool):
            fail('服务器上没有 %s（备份要用）。运行 deploy/server-setup.sh 会自动安装。' % tool)

# ---------------------------------------------------------------- result
for m in ok:
    print('✓ ' + m)
for m in warnings:
    print('! ' + m)
for m in errors:
    print('✗ ' + m)
if errors:
    print('\n还有 %d 项必须处理，处理完再上线。' % len(errors))
    sys.exit(1)
print('\n可以上线。' + ('（另有 %d 条建议，见上方「!」）' % len(warnings) if warnings else ''))
