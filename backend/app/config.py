"""Settings, read from environment variables (see deploy/.env.example)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _env(name, default=None):
    v = os.environ.get(name)
    return v if v not in (None, '') else default


class Settings:
    def __init__(self):
        self.dev_mode = _env('DEV_MODE', '0') == '1'
        self.database_url = _env('DATABASE_URL', 'postgresql+psycopg://minibay@/minibay?host=/tmp/pg&port=5433')
        self.secret_key = _env('SECRET_KEY', 'dev-secret-change-me' if self.dev_mode else None)
        if not self.secret_key:
            raise RuntimeError('SECRET_KEY is not set')
        # Fernet key that encrypts machine passwords and remote-tool codes in the database.
        # In development it is derived from SECRET_KEY when not set.
        self.fernet_key = _env('FERNET_KEY')
        if not self.fernet_key and not self.dev_mode:
            raise RuntimeError('FERNET_KEY is not set')
        self.site_url = _env('SITE_URL', 'http://localhost:8000').rstrip('/')
        self.prices_path = _env('PRICES_PATH', os.path.join(HERE, '..', '..', 'tools', 'prices.json'))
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
        self.cookie_secure = self.site_url.startswith('https://')
        self.run_tasks = _env('RUN_TASKS', '1') == '1'
        # Back office protection: two-step sign-in for every admin (on by default) and an optional IP allowlist.
        self.admin_require_2fa = _env('ADMIN_REQUIRE_2FA', '0' if self.dev_mode else '1') == '1'
        self.admin_allow_ips = [x.strip() for x in (_env('ADMIN_ALLOW_IPS', '') or '').split(',') if x.strip()]
        if not self.dev_mode:
            problems = []
            if len(self.secret_key) < 32 or self.secret_key == 'dev-secret-change-me':
                problems.append('SECRET_KEY must be a random string of at least 32 characters')
            if not self.cookie_secure:
                problems.append('SITE_URL must start with https:// in production')
            if problems:
                raise RuntimeError('; '.join(problems))


settings = Settings()
