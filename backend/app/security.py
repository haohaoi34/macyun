"""Passwords, sessions, CSRF and encryption of machine credentials."""
import base64
import hashlib
import ipaddress
import hmac
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
import logging

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session as DB

from .config import settings
from .db import get_db
from .models import Session, User, now

# Over HTTPS the cookies get the __Host- prefix: browsers then refuse them unless they are Secure, host-only and path=/.
# The website and the back office use separate cookies and separate kinds of session: signing in on the website
# (password only) never opens the back office, which needs its own sign-in with the authenticator code.
COOKIE = '__Host-mb_session' if settings.cookie_secure else 'mb_session'
ADMIN_COOKIE = '__Host-mb_admin' if settings.cookie_secure else 'mb_admin'
ADMIN_IDLE = timedelta(minutes=30)          # back-office sessions end after 30 minutes without a request
ADMIN_MAX = timedelta(hours=12)             # and after 12 hours in any case
SCREEN_MAX = timedelta(days=30)             # read-only wall-screen accounts (role "screen"): only from their own addresses
USER_SEEN = timedelta(minutes=10)           # customer sessions note when they were last used, for the account page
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


_fernet = None
log = logging.getLogger('macyun.security')


def _f():
    """FERNET_KEY may hold several keys, newest first: everything is encrypted with the first and opens with any.
    A key that is not valid stops the program (config.py checks it at start) instead of silently using another one."""
    global _fernet
    if _fernet is None:
        if settings.fernet_key:
            _fernet = MultiFernet([Fernet(k.strip().encode()) for k in settings.fernet_key.split(',') if k.strip()])
        else:                                   # development only: config.py refuses a missing key in production
            _fernet = MultiFernet([Fernet(base64.urlsafe_b64encode(hashlib.sha256(settings.secret_key.encode()).digest()))])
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
        log.error('a stored secret cannot be decrypted with FERNET_KEY (wrong key, or the old key was removed too early)')
        return ''


def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_session(db: DB, user: User, request: Request, remember: bool):
    """A website session (customer sign-in)."""
    token = secrets.token_urlsafe(32)
    days = 30 if remember else 1
    db.add(Session(id=_digest(token), user_id=user.id, expires_at=now() + timedelta(days=days), kind='user', last_seen_at=now(),
                   ip=client_ip(request), user_agent=(request.headers.get('user-agent') or '')[:255]))
    user.last_login_at = now()
    return token, days


def new_admin_session(db: DB, user: User, request: Request, mfa: bool):
    """A back-office session. mfa: the authenticator code was checked at sign-in."""
    token = secrets.token_urlsafe(32)
    t = now()
    life = SCREEN_MAX if user.admin_role == 'screen' else ADMIN_MAX
    db.add(Session(id=_digest(token), user_id=user.id, expires_at=t + life, kind='admin', mfa=mfa, last_seen_at=t,
                   ip=client_ip(request), user_agent=(request.headers.get('user-agent') or '')[:255]))
    user.last_login_at = t
    return token


def set_cookie(response, token, days):
    response.set_cookie(COOKIE, token, max_age=days * 86400, httponly=True, secure=settings.cookie_secure, samesite='lax', path='/')


def clear_cookie(response):
    response.delete_cookie(COOKIE, path='/', secure=settings.cookie_secure, httponly=True, samesite='lax')


def set_admin_cookie(response, token):
    """No max-age: the cookie goes when the browser closes. SameSite=Strict: no other site can start a request with it."""
    response.set_cookie(ADMIN_COOKIE, token, httponly=True, secure=settings.cookie_secure, samesite='strict', path='/')


def clear_admin_cookie(response):
    response.delete_cookie(ADMIN_COOKIE, path='/', secure=settings.cookie_secure, httponly=True, samesite='strict')


def _from_proxy(peer):
    """True when the connection comes from our own reverse proxy (Caddy in the same Docker network: a private or
    loopback address) or from the test client: only then is X-Forwarded-For believed. Anybody reaching the app
    directly from the internet cannot pose as another address this way."""
    try:
        a = ipaddress.ip_address(peer)
    except ValueError:
        return True                                   # not an address at all: the test client, a Unix socket
    return a.is_private or a.is_loopback


def client_ip(request: Request):
    peer = request.client.host if request.client else ''
    fwd = request.headers.get('x-forwarded-for')
    return (fwd.split(',')[0].strip() if fwd and _from_proxy(peer) else peer)[:64]


def current_user(request: Request, db: DB = Depends(get_db)):
    """The signed-in website user, or None. Back-office sessions are not accepted here."""
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    s = db.get(Session, _digest(token))
    t = now()
    if not s or s.kind != 'user' or s.expires_at < t or s.user.status != 'active':
        return None
    if not s.last_seen_at or t - s.last_seen_at > USER_SEEN:
        s.last_seen_at = t
        db.commit()
    request.state.session_id = s.id
    return s.user


def current_admin_session(request: Request, db: DB):
    """The back-office session of this request, or None. Website sessions are never accepted here."""
    token = request.cookies.get(ADMIN_COOKIE)
    if not token:
        return None
    s = db.get(Session, _digest(token))
    t = now()
    if not s or s.kind != 'admin' or s.expires_at < t or s.user.status != 'active' or s.user.role != 'admin':
        return None
    idle = SCREEN_MAX if s.user.admin_role == 'screen' else ADMIN_IDLE    # a wall screen polls all day; nights off are fine
    if not s.last_seen_at or t - s.last_seen_at > idle:
        db.delete(s)
        db.commit()
        return None
    if (t - s.last_seen_at).total_seconds() > 30:
        s.last_seen_at = t
        db.commit()
    request.state.session_id = s.id
    return s


def require_user(user: User | None = Depends(current_user)):
    if not user:
        raise HTTPException(401, 'login_required')
    return user


def require_admin(user: User | None = Depends(current_user)):
    if not user or user.role != 'admin':
        raise HTTPException(403, 'admin_only')
    return user


def end_session(db: DB, request: Request, cookie=None):
    token = request.cookies.get(cookie or COOKIE)
    if token:
        s = db.get(Session, _digest(token))
        if s:
            db.delete(s)


def csrf_token(request: Request):
    """For the server-rendered admin forms: an HMAC of the session id."""
    sid = getattr(request.state, 'session_id', '') or ''
    return hmac.new(settings.secret_key.encode(), ('csrf:' + sid).encode(), hashlib.sha256).hexdigest()


def check_csrf(request: Request, token: str):
    if not token or not token.isascii() or not hmac.compare_digest(token, csrf_token(request)):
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
