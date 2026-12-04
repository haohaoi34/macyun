"""Settings, read from environment variables (see deploy/.env.example)."""
import os
from ipaddress import ip_network
from urllib.parse import quote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))


def _env(name, default=None):
    v = os.environ.get(name)
    return v if v not in (None, '') else default


class Settings:
    def __init__(self):
        self.dev_mode = _env('DEV_MODE', '0') == '1'
        self.database_url = _env('DATABASE_URL')
        if not self.database_url:
            db_user, db_password = _env('DB_USER'), _env('DB_PASSWORD')
            db_name = _env('DB_NAME', 'minibay')
            if db_user and db_password:
                self.database_url = 'postgresql+psycopg://%s:%s@db:5432/%s' % (
                    quote(db_user, safe=''), quote(db_password, safe=''), quote(db_name, safe=''))
            elif self.dev_mode:
                self.database_url = 'postgresql+psycopg://minibay@/minibay?host=/tmp/pg&port=5433'
            else:
                raise RuntimeError('Set DATABASE_URL or DB_USER and DB_PASSWORD')
        self.secret_key = _env('SECRET_KEY', 'dev-secret-change-me' if self.dev_mode else None)
        if not self.secret_key:
            raise RuntimeError('SECRET_KEY is not set')
        # Fernet key that encrypts machine passwords and remote-tool codes in the database. To change it, put the new key
        # first and keep the old one after a comma (FERNET_KEY=new,old): new secrets use the new key, old ones still open.
        # In development it is derived from SECRET_KEY when not set.
        self.fernet_key = _env('FERNET_KEY')
        if not self.fernet_key and not self.dev_mode:
            raise RuntimeError('FERNET_KEY is not set')
        self.site_url = _env('SITE_URL', 'http://localhost:8000').rstrip('/')
        self.prices_path = _env('PRICES_PATH', os.path.join(HERE, '..', '..', 'tools', 'prices.json'))
        # Installers the Mac agent downloads (UU 远程, 向日葵 ...). Caddy serves this folder at /agent-files/.
        self.agent_packages_dir = _env('AGENT_PACKAGES_DIR', os.path.join(HERE, '..', '..', 'deploy', 'agent-packages'))
        self.smtp_host = _env('SMTP_HOST')
        self.smtp_port = int(_env('SMTP_PORT', '465'))
        self.smtp_user = _env('SMTP_USER')
        self.smtp_password = _env('SMTP_PASSWORD')
        self.smtp_from = _env('SMTP_FROM', self.smtp_user)
        self.smtp_tls = _env('SMTP_TLS', 'ssl')            # ssl | starttls | none
        self.admin_email = _env('ADMIN_EMAIL')             # who gets new-order and pre-order alerts
        self.preorder_hours = int(_env('PREORDER_HOURS', '72'))
        self.unpaid_minutes = int(_env('UNPAID_MINUTES', '30'))
        self.retention_days = int(_env('RETENTION_DAYS', '7'))
        site = urlsplit(self.site_url)
        self.cookie_secure = site.scheme == 'https'
        self.run_tasks = _env('RUN_TASKS', '1') == '1'
        # Back office protection: two-step sign-in for every admin (on by default) and an optional IP allowlist.
        self.admin_require_2fa = _env('ADMIN_REQUIRE_2FA', '0' if self.dev_mode else '1') == '1'
        self.admin_allow_ips = [x.strip() for x in (_env('ADMIN_ALLOW_IPS', '') or '').split(',') if x.strip()]
        host = site.hostname or ''
        if self.dev_mode:
            if host not in ('localhost', '127.0.0.1', '::1', 'testserver') and not host.endswith(('.test', '.localhost')):
                raise RuntimeError('DEV_MODE=1 is refused for %s: development mode is only for local machines' % self.site_url)
        if not self.dev_mode:
            problems = []
            from cryptography.fernet import Fernet
            for k in (self.fernet_key or '').split(','):
                try:
                    Fernet(k.strip().encode())
                except Exception:
                    problems.append('FERNET_KEY is not a valid key (one or more comma-separated Fernet keys, newest first)')
                    break
            if len(self.secret_key) < 32 or self.secret_key == 'dev-secret-change-me':
                problems.append('SECRET_KEY must be a random string of at least 32 characters')
            if site.scheme != 'https' or not host or site.username or site.password or site.path or site.query or site.fragment:
                problems.append('SITE_URL must be a canonical HTTPS origin in production')
            if self.smtp_tls not in ('ssl', 'starttls'):
                problems.append('SMTP_TLS must be ssl or starttls in production')
            if not self.admin_require_2fa:
                problems.append('ADMIN_REQUIRE_2FA must be enabled in production')
            if not self.run_tasks:
                problems.append('RUN_TASKS must be enabled in this production deployment')
            try:
                self.admin_allow_ips = [str(ip_network(value, strict=False)) for value in self.admin_allow_ips]
            except ValueError:
                problems.append('ADMIN_ALLOW_IPS must contain IP addresses or CIDR networks')
            if problems:
                raise RuntimeError('; '.join(problems))


settings = Settings()
