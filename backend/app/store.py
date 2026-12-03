"""Settings an admin can change in the back office (exchange rate, payment gateway). Stored in the settings table."""
from sqlalchemy.orm import Session as DB

from .models import Setting
from .security import seal, unseal

DEFAULTS = {
    'rate': '7.20',                 # CNY per USD charged at checkout
    'epay_gateway': '',             # e.g. https://pay.example.com/  (submit.php is appended)
    'epay_pid': '',
    'epay_key': '',                 # stored encrypted
    'pay_alipay': '1',
    'pay_wxpay': '1',
    'site_name': 'macyun',
}
SECRET = {'epay_key'}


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


def rate(db: DB):
    from decimal import Decimal, InvalidOperation
    try:
        r = Decimal(get(db, 'rate'))
        return r if r > 0 else Decimal(DEFAULTS['rate'])
    except InvalidOperation:
        return Decimal(DEFAULTS['rate'])


def pay_methods(db: DB):
    return [m for m in ('alipay', 'wxpay') if get(db, 'pay_' + m) == '1']


def epay_ready(db: DB):
    return bool(get(db, 'epay_gateway') and get(db, 'epay_pid') and get(db, 'epay_key'))
