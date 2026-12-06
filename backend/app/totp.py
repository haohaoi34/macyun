"""Time-based one-time passwords (RFC 6238: SHA-1, 30 seconds, 6 digits), as used by Google Authenticator,
Microsoft Authenticator, 1Password and the iOS Passwords app. Codes cannot be used twice."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def new_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip('=')


def code_at(secret, step):
    key = base64.b32decode(secret + '=' * (-len(secret) % 8))
    digest = hmac.new(key, struct.pack('>Q', step), hashlib.sha1).digest()
    offset = digest[-1] & 15
    return '%06d' % ((struct.unpack('>I', digest[offset:offset + 4])[0] & 0x7fffffff) % 1000000)


def verify(secret, code, last_step=None, at=None):
    """The time step the code belongs to (now, or 30 s either side), or None. Steps up to last_step are refused."""
    code = ''.join(c for c in str(code or '') if c.isdigit())
    if not secret or len(code) != 6 or not code.isascii():
        return None
    now = int((at if at is not None else time.time()) // 30)
    for step in (now - 1, now, now + 1):
        if (last_step is None or step > last_step) and hmac.compare_digest(code_at(secret, step), code):
            return step
    return None


def uri(secret, account, issuer='macyun'):
    return 'otpauth://totp/%s:%s?secret=%s&issuer=%s&digits=6&period=30' % (quote(issuer), quote(account), secret, quote(issuer))
