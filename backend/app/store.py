"""Settings an admin can change in the back office (exchange rate, payment gateway). Stored in the settings table."""
from sqlalchemy.orm import Session as DB

from .models import Setting
from .security import seal, unseal

DEFAULTS = {
    'rate': '7.20',                 # CNY per USD charged at checkout
    'epay_gateway': '',             # e.g. https://pay.example.com/  (submit.php is appended)
    'epay_pid': '',
    'epay_key': '',                 # stored encrypted
    'epay_verify': '1',             # before crediting an Alipay payment, look the order up at the gateway as well
    'epusdt_base': '',              # your epusdt address, e.g. https://pay.macyun.top
    'epusdt_pid': '',
    'epusdt_key': '',               # stored encrypted
    'epusdt_token': '',             # token and network: both empty lets the customer choose on the epusdt checkout page
    'epusdt_network': '',
    'pay_alipay': '1',
    'pay_usdt': '1',
    'tg_token': '',                 # Telegram bot token, stored encrypted
    'site_name': 'macyun',
    'credit_grace_days': '7',       # days a customer has to repay a negative balance before new orders and renewals stop
    'api_open': '1',                # accept new API applications
    'last_backup': '',              # JSON written by deploy/backup.sh through app.cli backup-ok
    # Fleet agent (see app/fleet.py and the 代理设置 page)
    'agent_enroll_key': '',         # secret the installer needs to register a Mac; stored encrypted
    'agent_enroll_key_until': '',   # the key stops working at this time (ISO); a new one is made in 代理设置
    'agent_enroll_serial': '',      # serial approved for the current one-time production token
    'agent_tenant_user': 'mac',     # macOS account the customer uses (SSH user, desktop)
    'agent_tenant_admin': '0',      # give that account administrator rights (then the agent's lock cannot be enforced)
    'agent_auto_list': '1',         # a Mac that finished set-up becomes 空闲 (deliverable) by itself
    'agent_auto_update': '1',       # agents update themselves when the server has a newer version
    'agent_interval': '30',         # seconds between heartbeats
    'agent_offline_minutes': '5',   # no heartbeat for this long = offline (not delivered, alert when rented)
    'agent_pkg_uu': '',             # UU 远程 installer: a file in deploy/agent-packages or an https:// link
    'agent_pkg_sunlogin': '',       # 向日葵 installer, same
    'agent_pkg_extra': '',          # more software to pre-install, one per line
    'agent_uu_app': '',             # path of the UU app on the Mac; empty = find it
    'agent_uu_cli': '',             # path of uuyc-cli on the Mac; empty = find it
    'agent_sunlogin_app': '',       # path of the 向日葵 app; empty = find it
    # Cloudflare Turnstile (bot check on sign-up, sign-in, password reset, tickets and colocation requests)
    'turnstile_on': '0',
    'turnstile_site_key': '',
    'turnstile_secret': '',         # stored encrypted
    # Outage compensation (sla.py): a rented Mac offline at least sla_min_minutes gets sla_factor times the downtime
    # added to the rental, rounded up to whole hours, at most sla_cap_hours per rental in 30 days.
    'sla_on': '1',
    'sla_min_minutes': '30',
    'sla_factor': '2',
    'sla_cap_hours': '168',
    # Receipts (receipts.py): our details printed on every receipt
    'invoice_company': '',
    'invoice_address': '',
    'invoice_tax_id': '',
    'invoice_email': '',
    'invoice_note': '',
    # Stock (stock.py): warn when a configuration that sells has fewer days of stock left than this
    'stock_alert_days': '7',
    # Monitoring (monitor.py): a dead man's switch the server pings every 5 minutes, and log shipping
    'heartbeat_url': '',            # stored encrypted (the address itself lets anyone fake the ping)
    'log_ship_url': '',
    'log_ship_token': '',           # stored encrypted
    'log_ship_on': '0',
    'prices_override': '',          # prices edited in the back office (JSON, same shape as tools/prices.json); empty = the file
}
SECRET = {'epay_key', 'epusdt_key', 'tg_token', 'agent_enroll_key', 'turnstile_secret', 'heartbeat_url', 'log_ship_token'}
METHODS = ('alipay', 'usdt')        # WeChat Pay is no longer offered


def get(db: DB, key):
    row = db.get(Setting, key)
    if row is None:
        return DEFAULTS.get(key, '')
    return unseal(row.value) if key in SECRET else row.value


def put(db: DB, key, value):
    value = '' if value is None else str(value).strip()
    if key in SECRET:
        if not value:
            return                  # an empty field keeps the stored key
        value = seal(value)
    row = db.get(Setting, key)
    if row is None:
        db.add(Setting(key=key, value=value))
    else:
        row.value = value
    db.flush()                      # the session does not autoflush: make the new value visible to store.get at once


def rate(db: DB):
    from decimal import Decimal, InvalidOperation
    try:
        r = Decimal(get(db, 'rate'))
        return r if r > 0 else Decimal(DEFAULTS['rate'])
    except InvalidOperation:
        return Decimal(DEFAULTS['rate'])


def pay_methods(db: DB):
    """Methods switched on in the back office and fully configured (in development every switched-on method)."""
    from .config import settings
    ready = {'alipay': epay_ready(db), 'usdt': epusdt_ready(db)}
    return [m for m in METHODS if get(db, 'pay_' + m) == '1' and (ready[m] or settings.dev_mode)]


def epay_ready(db: DB):
    return bool(get(db, 'epay_gateway') and get(db, 'epay_pid') and get(db, 'epay_key'))


def epusdt_ready(db: DB):
    return bool(get(db, 'epusdt_base') and get(db, 'epusdt_pid') and get(db, 'epusdt_key'))
