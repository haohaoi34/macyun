"""Passwords, sessions, CSRF and encryption of machine credentials."""
import base64
import hashlib
import hmac
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session as DB

from .config import settings
from .db import get_db
from .models import Session, User, now

# Over HTTPS the cookie gets the __Host- prefix: browsers then refuse it unless it is Secure, host-only and path=/.
COOKIE = '__Host-mb_session' if settings.cookie_secure else 'mb_session'
_ph = PasswordHasher()
_DUMMY = None


def burn_password_time(pw):
    """Spend the same time as a real check when the account does not exist, so response times do not reveal which
    email addresses are registered."""
    global _DUMMY
    if _DUMMY is None:
        _DUMMY = _ph.hash('not-a-real-password-1')
    check_password(_DUMMY, pw or '')


def hash_password(pw):
    return _ph.hash(pw)


def check_password(hashed, pw):
    try:
        return _ph.verify(hashed, pw)
    except VerificationError:
        return False
    except Exception:
        return False


def password_ok(pw):
    """At least 8 characters, with letters and digits (the rule the sign-up form states)."""
    return isinstance(pw, str) and 8 <= len(pw) <= 128 and any(c.isalpha() for c in pw) and any(c.isdigit() for c in pw)


def _key():
    if settings.fernet_key:
        return settings.fernet_key.encode()
    return base64.urlsafe_b64encode(hashlib.sha256(settings.secret_key.encode()).digest())


_fernet = None


def _f():
    global _fernet
    if _fernet is None:
        try:
            _fernet = Fernet(_key())
        except Exception:
            _fernet = Fernet(base64.urlsafe_b64encode(hashlib.sha256(settings.secret_key.encode()).digest()))
    return _fernet


def seal(text):
    """Encrypt a secret for storage. None stays None."""
    if text in (None, ''):
        return None
    return _f().encrypt(text.encode()).decode()


def unseal(token):
    if not token:
        return ''
    try:
        return _f().decrypt(token.encode()).decode()
    except InvalidToken:
        return ''


def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_session(db: DB, user: User, request: Request, remember: bool):
    token = secrets.token_urlsafe(32)
    days = 30 if remember else 1
    db.add(Session(id=_digest(token), user_id=user.id, expires_at=now() + timedelta(days=days),
                   ip=client_ip(request), user_agent=(request.headers.get('user-agent') or '')[:255]))
    user.last_login_at = now()
    return token, days


def set_cookie(response, token, days):
    response.set_cookie(COOKIE, token, max_age=days * 86400, httponly=True, secure=settings.cookie_secure, samesite='lax', path='/')


def clear_cookie(response):
    response.delete_cookie(COOKIE, path='/', secure=settings.cookie_secure, httponly=True, samesite='lax')


def client_ip(request: Request):
    fwd = request.headers.get('x-forwarded-for')
    return (fwd.split(',')[0].strip() if fwd else (request.client.host if request.client else ''))[:64]


def current_user(request: Request, db: DB = Depends(get_db)):
    """The signed-in user, or None."""
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    s = db.get(Session, _digest(token))
    if not s or s.expires_at < now() or s.user.status != 'active':
        return None
    request.state.session_id = s.id
    return s.user


def require_user(user: User | None = Depends(current_user)):
    if not user:
        raise HTTPException(401, 'login_required')
    return user


def require_admin(user: User | None = Depends(current_user)):
    if not user or user.role != 'admin':
        raise HTTPException(403, 'admin_only')
    return user


def end_session(db: DB, request: Request):
    token = request.cookies.get(COOKIE)
    if token:
        s = db.get(Session, _digest(token))
        if s:
            db.delete(s)


def csrf_token(request: Request):
    """For the server-rendered admin forms: an HMAC of the session id."""
    sid = getattr(request.state, 'session_id', '') or ''
    return hmac.new(settings.secret_key.encode(), ('csrf:' + sid).encode(), hashlib.sha256).hexdigest()


def check_csrf(request: Request, token: str):
    if not token or not hmac.compare_digest(token, csrf_token(request)):
        raise HTTPException(400, 'bad_csrf')


def api_guard(request: Request):
    """State-changing API calls must carry the X-MB header. Browsers do not send custom headers on cross-site
    form posts, so this blocks CSRF without a token."""
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE') and request.headers.get('x-mb') != '1':
        raise HTTPException(400, 'bad_request')


def hash_code(code):
    return hmac.new(settings.secret_key.encode(), code.encode(), hashlib.sha256).hexdigest()


def new_code():
    return '%06d' % secrets.randbelow(1000000)
