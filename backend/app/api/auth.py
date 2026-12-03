"""Sign-up with an email code, sign-in, sign-out, password reset, profile."""
import hmac
import re
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import Session as DB

from .. import mailer, ratelimit
from ..db import get_db
from ..models import EmailCode, Session, User, now
from ..security import (burn_password_time, check_password, clear_cookie, client_ip, end_session, hash_code, hash_password, new_code, new_session,
                        password_ok, require_user, set_cookie)

router = APIRouter(prefix='/api')
EMAIL = re.compile(r'^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$')
CODE_MINUTES = 10


def clean_email(e):
    e = (e or '').strip().lower()
    if len(e) > 254 or not EMAIL.match(e):
        raise HTTPException(400, 'bad_email')
    return e


def me_json(u: User):
    return {'email': u.email, 'lang': u.lang, 'contact': u.contact, 'created_at': u.created_at.isoformat(), 'admin': u.role == 'admin'}


class CodeIn(BaseModel):
    email: str
    purpose: str = 'register'
    lang: str = 'en'


@router.post('/auth/code')
def send_code(body: CodeIn, request: Request, db: DB = Depends(get_db)):
    email = clean_email(body.email)
    if body.purpose not in ('register', 'reset'):
        raise HTTPException(400, 'bad_request')
    ip = client_ip(request)
    ratelimit.hit('code:ip:' + ip, 10, 3600)
    ratelimit.hit('code:mail:' + email, 1, 60)
    ratelimit.hit('code:mail-day:' + email, 8, 86400)      # no mail bombing of one address
    exists = db.execute(select(User.id).where(User.email == email)).first() is not None
    if body.purpose == 'register' and exists:
        raise HTTPException(409, 'email_taken')
    if body.purpose == 'reset' and not exists:
        return {'ok': True}         # do not reveal which addresses have accounts
    db.execute(update(EmailCode).where(EmailCode.email == email, EmailCode.purpose == body.purpose, EmailCode.used.is_(False))
               .values(used=True))
    code = new_code()
    db.add(EmailCode(email=email, purpose=body.purpose, code_hash=hash_code(code), expires_at=now() + timedelta(minutes=CODE_MINUTES), ip=ip))
    mailer.send_code(db, email, body.lang, body.purpose, code, CODE_MINUTES)
    db.commit()
    mailer.kick()
    return {'ok': True}


def use_code(db: DB, email, purpose, code):
    row = db.execute(select(EmailCode).where(EmailCode.email == email, EmailCode.purpose == purpose, EmailCode.used.is_(False))
                     .order_by(EmailCode.id.desc()).limit(1).with_for_update()).scalar_one_or_none()
    if not row or row.expires_at < now():
        raise HTTPException(400, 'code_expired')
    row.attempts += 1
    if row.attempts > 5:
        row.used = True
        db.commit()
        raise HTTPException(400, 'code_expired')
    if not hmac.compare_digest(row.code_hash, hash_code((code or '').strip()[:12])):
        db.commit()
        raise HTTPException(400, 'code_wrong')
    row.used = True


class RegisterIn(BaseModel):
    email: str
    code: str
    password: str
    lang: str = 'en'


@router.post('/auth/register')
def register(body: RegisterIn, request: Request, response: Response, db: DB = Depends(get_db)):
    email = clean_email(body.email)
    ratelimit.hit('register:ip:' + client_ip(request), 20, 3600)
    if not password_ok(body.password):
        raise HTTPException(400, 'weak_password')
    if db.execute(select(User.id).where(User.email == email)).first():
        raise HTTPException(409, 'email_taken')
    use_code(db, email, 'register', body.code)
    u = User(email=email, password_hash=hash_password(body.password), lang=mailer.lang_of(body.lang), role='user')
    db.add(u)
    db.flush()
    token, days = new_session(db, u, request, remember=True)
    db.commit()
    set_cookie(response, token, days)
    return me_json(u)


class LoginIn(BaseModel):
    email: str
    password: str
    remember: bool = True


@router.post('/auth/login')
def login(body: LoginIn, request: Request, response: Response, db: DB = Depends(get_db)):
    email = (body.email or '').strip().lower()[:254]
    ip = client_ip(request)
    # Per IP, per address from this IP, and a looser per-address cap, so an attacker cannot lock a customer out.
    ratelimit.hit('login:ip:' + ip, 30, 900)
    ratelimit.hit('login:mail-ip:%s:%s' % (email, ip), 10, 900)
    ratelimit.hit('login:mail:' + email, 60, 900)
    u = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not u:
        burn_password_time(body.password)
        raise HTTPException(401, 'bad_login')
    if not check_password(u.password_hash, (body.password or '')[:256]):
        raise HTTPException(401, 'bad_login')
    if u.status != 'active':
        raise HTTPException(403, 'disabled')
    token, days = new_session(db, u, request, body.remember)
    db.commit()
    ratelimit.reset('login:mail-ip:%s:%s' % (email, ip))
    set_cookie(response, token, days)
    return me_json(u)


@router.post('/auth/logout')
def logout(request: Request, response: Response, db: DB = Depends(get_db)):
    end_session(db, request)
    db.commit()
    clear_cookie(response)
    return {'ok': True}


class ResetIn(BaseModel):
    email: str
    code: str
    password: str


@router.post('/auth/reset')
def reset(body: ResetIn, request: Request, response: Response, db: DB = Depends(get_db)):
    email = clean_email(body.email)
    ratelimit.hit('reset:ip:' + client_ip(request), 20, 3600)
    if not password_ok(body.password):
        raise HTTPException(400, 'weak_password')
    u = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not u:
        raise HTTPException(400, 'code_expired')
    use_code(db, email, 'reset', body.code)
    u.password_hash = hash_password(body.password)
    db.query(Session).filter(Session.user_id == u.id).delete()       # sign out everywhere
    if u.status != 'active':
        db.commit()
        raise HTTPException(403, 'disabled')
    token, days = new_session(db, u, request, remember=True)
    db.commit()
    set_cookie(response, token, days)
    return me_json(u)


@router.get('/me')
def me(user: User = Depends(require_user)):
    return me_json(user)


class MeIn(BaseModel):
    lang: str | None = None
    contact: str | None = None


@router.patch('/me')
def update_me(body: MeIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    u = db.merge(user)
    if body.lang:
        u.lang = mailer.lang_of(body.lang)
    if body.contact is not None:
        u.contact = body.contact.strip()[:120] or None
    db.commit()
    return me_json(u)


class PasswordIn(BaseModel):
    old: str
    new: str


@router.post('/me/password')
def change_password(body: PasswordIn, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('pw:user:%d' % user.id, 10, 900)
    u = db.merge(user)
    if not check_password(u.password_hash, body.old or ''):
        raise HTTPException(400, 'bad_password')
    if not password_ok(body.new):
        raise HTTPException(400, 'weak_password')
    u.password_hash = hash_password(body.new)
    keep = getattr(request.state, 'session_id', None)
    db.query(Session).filter(Session.user_id == u.id, Session.id != keep).delete()   # sign out other devices
    db.commit()
    return {'ok': True}
