"""Two-step sign-in for customers: an authenticator app (TOTP, the same scheme the back office uses) plus ten one-time
recovery codes for a lost phone. Only sha256 digests of the recovery codes are stored."""
import hashlib
import json
import secrets

from . import totp
from .security import unseal

ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'          # no 0/o, 1/l/i: easy to read back from paper


def _norm(code):
    return ''.join(c for c in str(code or '').lower() if c.isalnum())


def _digest(code):
    return hashlib.sha256(_norm(code).encode()).hexdigest()


def new_recovery_codes(n=10):
    """Fresh codes as shown to the customer (xxxxx-xxxxx) and the JSON to store."""
    codes = ['%s-%s' % (''.join(secrets.choice(ALPHABET) for _ in range(5)), ''.join(secrets.choice(ALPHABET) for _ in range(5)))
             for _ in range(n)]
    return codes, json.dumps([_digest(c) for c in codes])


def recovery_left(user):
    try:
        return len(json.loads(user.recovery_codes or '[]'))
    except ValueError:
        return 0


def check(user, code):
    """True when code is the current authenticator code or an unused recovery code; uses it up either way (the TOTP
    step is remembered, the recovery code is removed). The caller commits."""
    if not user.totp_enabled or not user.totp_secret:
        return False
    raw = str(code or '').strip()
    digits = ''.join(c for c in raw if c.isdigit())
    if len(digits) == 6 and len(_norm(raw)) == 6:
        step = totp.verify(unseal(user.totp_secret), digits, user.totp_last)
        if step is None:
            return False
        user.totp_last = step
        return True
    if len(_norm(raw)) != 10:
        return False
    try:
        left = json.loads(user.recovery_codes or '[]')
    except ValueError:
        left = []
    d = _digest(raw)
    if d not in left:
        return False
    left.remove(d)
    user.recovery_codes = json.dumps(left)
    return True
