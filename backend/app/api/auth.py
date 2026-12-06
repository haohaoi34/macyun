"""Sign-up with an email code, sign-in, sign-out, password reset, profile."""
import hmac
import re
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session as DB

from .. import captcha, guest, legal, mailer, notify, ratelimit, twostep
from ..config import settings
from ..db import get_db
from ..models import ApiKey, AuditLog, EmailCode, OutMail, Session, User, now
from ..security import (burn_password_time, check_password, clear_cookie, client_ip, end_session, hash_code, hash_password, new_code, new_session,
                        password_ok, require_user, set_cookie)

router = APIRouter(prefix='/api')
EMAIL = re.compile(r'^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$')
CODE_MINUTES = 10
CODE_FAILS_PER_DAY = 10          # wrong codes per address per day, across all codes sent to it
MAIL_PER_HOUR = 300              # sign-up and reset mails per hour for the whole site; more means someone abuses the form


def clean_email(e):
    e = (e or '').strip().lower()
    if len(e) > 254 or not EMAIL.match(e):
        raise HTTPException(400, 'bad_email')
    return e


def me_json(u: User):
    j = {'id': u.id, 'email': u.email, 'lang': u.lang, 'contact': u.contact, 'created_at': u.created_at.isoformat(), 'admin': u.role == 'admin',
         'billing': {'name': u.bill_name, 'company': u.bill_company, 'tax_id': u.bill_tax_id, 'address': u.bill_address},
         'api': u.api_access == 'approved', 'totp': bool(u.totp_enabled and u.role != 'admin'),
         'notify': {k: mailer.wants(u, k) for k in mailer.OPTIONAL}}
    if (u.rent_discount_pct or u.ai_discount_pct) and (not u.discount_until or u.discount_until > now()):
        j['discount'] = {'rent_pct': u.rent_discount_pct or 0, 'ai_pct': u.ai_discount_pct or 0,
                         'until': u.discount_until.isoformat() if u.discount_until else None}
    return j


class CodeIn(BaseModel):
    email: str
    purpose: str = 'register'
    lang: str = 'en'
    captcha: str = ''               # Cloudflare Turnstile token, when the bot check is on


@router.post('/auth/code')
def send_code(body: CodeIn, request: Request, db: DB = Depends(get_db)):
    email = clean_email(body.email)
    if body.purpose not in ('register', 'reset'):
        raise HTTPException(400, 'bad_request')
    ip = client_ip(request)
    ratelimit.hit('code:ip:' + ratelimit.ip_key(ip), 10, 3600)
    captcha.check(db, request, body.captcha, 'code')
    ratelimit.hit('code:mail:' + email, 1, 60)
    ratelimit.hit('code:mail-day:' + email, 8, 86400)      # no mail bombing of one address
    recent = db.execute(select(func.count()).select_from(OutMail).where(OutMail.kind.in_(('code', 'exists')),
                                                                        OutMail.created_at > now() - timedelta(hours=1))).scalar_one()
    if recent >= MAIL_PER_HOUR:
        notify.security_once('mail-flood', '<b>验证码邮件发送量异常</b>\n过去一小时已经发出 %d 封注册和重置密码邮件，已暂停发送。'
                             '可能有人在用网站的表单轰炸别人的邮箱。' % recent, minutes=30)
        raise HTTPException(503, 'try_later')
    u = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    # The answer is the same whether or not the address has an account, so nobody can find out who is registered.
    # An address that only bought without an account (a guest account) signs up like a new one.
    if body.purpose == 'register' and u and u.status != 'guest':
        mailer.send_account_exists(db, email, body.lang)
        db.commit()
        mailer.kick()
        return {'ok': True}
    if body.purpose == 'reset' and (not u or u.role == 'admin'):
        return {'ok': True}         # admins reset their password on the server (python -m app.cli reset-password)
    db.execute(update(EmailCode).where(EmailCode.email == email, EmailCode.purpose == body.purpose, EmailCode.used.is_(False))
               .values(used=True))
    code = new_code()
    db.add(EmailCode(email=email, purpose=body.purpose, code_hash=hash_code(code), expires_at=now() + timedelta(minutes=CODE_MINUTES), ip=ip))
    mailer.send_code(db, email, body.lang, body.purpose, code, CODE_MINUTES)
    db.commit()
    mailer.kick()
    return {'ok': True}


def peek_code(db: DB, email, purpose, code):
    """Raises like use_code when the code is wrong (and counts the failure), but leaves a right code unused."""
    row = db.execute(select(EmailCode).where(EmailCode.email == email, EmailCode.purpose == purpose, EmailCode.used.is_(False))
                     .order_by(EmailCode.id.desc()).limit(1)).scalar_one_or_none()
    if row and row.expires_at >= now() and row.attempts < 5 and hmac.compare_digest(row.code_hash, hash_code((code or '').strip()[:12])):
        return
    use_code(db, email, purpose, code)


def use_code(db: DB, email, purpose, code):
    if ratelimit.count('code-fail:' + email, 86400) >= CODE_FAILS_PER_DAY:
        raise HTTPException(429, 'too_many')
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
        try:
            ratelimit.hit('code-fail:' + email, CODE_FAILS_PER_DAY, 86400)
        except HTTPException:
            row.used = True
        db.commit()
        raise HTTPException(400, 'code_wrong')
    row.used = True


class RegisterIn(BaseModel):
    email: str
    code: str
    password: str
    lang: str = 'en'
    terms_accepted: bool = False
    terms_version: str = ''


@router.post('/auth/register')
def register(body: RegisterIn, request: Request, response: Response, db: DB = Depends(get_db)):
    email = clean_email(body.email)
    ratelimit.hit('register:ip:' + ratelimit.ip_key(client_ip(request)), 20, 3600)
    if not password_ok(body.password):
        raise HTTPException(400, 'weak_password')
    accepted = body.terms_accepted and body.terms_version == legal.terms_version()
    if not accepted and not settings.dev_mode:
        raise HTTPException(400, 'terms_required')
    use_code(db, email, 'register', body.code)      # first: an address that has an account never got a sign-up code
    u = db.execute(select(User).where(User.email == email).with_for_update()).scalar_one_or_none()
    claimed = None
    if u is not None and u.status != 'guest':
        raise HTTPException(409, 'email_taken')
    if u is not None:
        # Bought without an account before: the code proved the mailbox, so the guest account (with the Macs and cards
        # bought under this address) becomes this customer's account.
        u.password_hash = hash_password(body.password)
        u.lang = mailer.lang_of(body.lang)
        claimed = guest.claim(db, u)
    else:
        u = User(email=email, password_hash=hash_password(body.password), lang=mailer.lang_of(body.lang), role='user')
        db.add(u)
        db.flush()
    if accepted:
        u.terms_version = body.terms_version
        u.terms_accepted_at = now()
    token, days = new_session(db, u, request, remember=True)
    mailer.send_welcome(db, u)
    db.commit()
    mailer.kick()
    set_cookie(response, token, days)
    return dict(me_json(u), claimed=claimed)


class LoginIn(BaseModel):
    email: str
    password: str
    remember: bool = True
    captcha: str = ''
    otp: str = ''                   # two-step sign-in: the authenticator code or a recovery code


def second_step(db: DB, u: User, otp, ip):
    """Accounts with two-step sign-in need the authenticator code (or a recovery code) after the password. The answer
    'otp_required' only comes after a correct password, so it tells nobody else whether the account uses it."""
    if not u.totp_enabled or u.role == 'admin':
        return
    if not (otp or '').strip():
        raise HTTPException(401, 'otp_required')
    ratelimit.hit('otp:user:%d' % u.id, 10, 900)
    if not twostep.check(u, otp):
        db.add(AuditLog(actor_id=u.id, action='user_2fa_failed', target=u.email, detail=ip))
        db.commit()
        raise HTTPException(401, 'bad_otp')


@router.post('/auth/login')
def login(body: LoginIn, request: Request, response: Response, db: DB = Depends(get_db)):
    email = (body.email or '').strip().lower()[:254]
    ip = client_ip(request)
    # Per IP, per address from this IP, and a looser per-address cap, so an attacker cannot lock a customer out.
    ratelimit.hit('login:ip:' + ratelimit.ip_key(ip), 30, 900)
    ratelimit.hit('login:mail-ip:%s:%s' % (email, ratelimit.ip_key(ip)), 10, 900)
    ratelimit.hit('login:mail:' + email, 60, 900)
    captcha.check(db, request, body.captcha, 'login')
    u = db.execute(select(User).where(User.email == email).with_for_update()).scalar_one_or_none()
    if not u or not u.password_hash:                 # no account, or a guest account (bought without one): no password
        burn_password_time(body.password)
        raise HTTPException(401, 'bad_login')
    if not check_password(u.password_hash, (body.password or '')[:256]):
        raise HTTPException(401, 'bad_login')
    if u.status != 'active':
        raise HTTPException(403, 'disabled')
    second_step(db, u, body.otp, ip)
    known = db.execute(select(Session.id).where(Session.user_id == u.id, Session.ip == ip).limit(1)).first()
    if not known and u.last_login_at:
        mailer.send_signin(db, u, ip, request.headers.get('user-agent', ''))      # a network this account has not used lately
    token, days = new_session(db, u, request, body.remember)
    db.commit()
    mailer.kick()
    ratelimit.reset('login:mail-ip:%s:%s' % (email, ratelimit.ip_key(ip)))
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
    otp: str = ''


@router.post('/auth/reset')
def reset(body: ResetIn, request: Request, response: Response, db: DB = Depends(get_db)):
    email = clean_email(body.email)
    ratelimit.hit('reset:ip:' + ratelimit.ip_key(client_ip(request)), 20, 3600)
    if not password_ok(body.password):
        raise HTTPException(400, 'weak_password')
    u = db.execute(select(User).where(User.email == email).with_for_update()).scalar_one_or_none()
    if not u or u.role == 'admin':
        raise HTTPException(400, 'code_expired')
    # The e-mailed code proves the mailbox, not the phone: with two-step sign-in on, the reset also needs the
    # authenticator (or a recovery code), checked before the e-mailed code is used up so the customer can retry.
    if u.totp_enabled:
        peek_code(db, email, 'reset', body.code)
        if not (body.otp or '').strip():
            raise HTTPException(401, 'otp_required')
        ratelimit.hit('otp:user:%d' % u.id, 10, 900)
        if not twostep.check(u, body.otp):
            raise HTTPException(401, 'bad_otp')
    use_code(db, email, 'reset', body.code)
    was_guest = u.status == 'guest'                 # "forgot password" after buying without an account: same as signing up
    u.password_hash = hash_password(body.password)
    db.query(Session).filter(Session.user_id == u.id).delete()       # sign out everywhere
    # Whoever reset the password may not be the person who made the API keys: every key stops working.
    revoked = db.query(ApiKey).filter(ApiKey.user_id == u.id, ApiKey.revoked_at.is_(None)).update({ApiKey.revoked_at: now()})
    if revoked:
        db.add(AuditLog(actor_id=u.id, action='api_key_revoke', target=u.email, detail='%d keys, password reset' % revoked))
    claimed = None
    if was_guest:
        claimed = guest.claim(db, u)
        mailer.send_welcome(db, u)
    else:
        mailer.send_password_changed(db, u, client_ip(request), reset=True)
    if u.status != 'active':
        db.commit()
        raise HTTPException(403, 'disabled')
    token, days = new_session(db, u, request, remember=True)
    db.commit()
    mailer.kick()
    set_cookie(response, token, days)
    return dict(me_json(u), claimed=claimed)


@router.get('/me')
def me(user: User = Depends(require_user)):
    return me_json(user)


class BillingIn(BaseModel):
    name: str = ''
    company: str = ''
    tax_id: str = ''
    address: str = ''


class NotifyIn(BaseModel):
    expiry: bool | None = None
    signin: bool | None = None
    service: bool | None = None


class MeIn(BaseModel):
    lang: str | None = None
    contact: str | None = None
    billing: BillingIn | None = None        # printed on receipts issued from now on
    notify: NotifyIn | None = None          # optional e-mails (mailer.OPTIONAL)


@router.patch('/me')
def update_me(body: MeIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    u = db.merge(user)
    if body.lang:
        u.lang = mailer.lang_of(body.lang)
    if body.contact is not None:
        u.contact = body.contact.strip()[:120] or None
    if body.billing is not None:
        b = body.billing
        u.bill_name = b.name.strip()[:120] or None
        u.bill_company = b.company.strip()[:160] or None
        u.bill_tax_id = b.tax_id.strip()[:64] or None
        u.bill_address = b.address.replace('\r\n', '\n').strip()[:500] or None
    if body.notify is not None:
        prefs = dict(u.notify or {})
        for k in mailer.OPTIONAL:
            v = getattr(body.notify, k)
            if v is not None:
                prefs[k] = bool(v)
        u.notify = prefs
    db.commit()
    return me_json(u)


class PasswordIn(BaseModel):
    old: str
    new: str


@router.post('/me/password')
def change_password(body: PasswordIn, request: Request, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('pw:user:%d' % user.id, 10, 900)
    db.refresh(user, with_for_update=True)
    u = user
    if not check_password(u.password_hash, body.old or ''):
        raise HTTPException(400, 'bad_password')
    if not password_ok(body.new):
        raise HTTPException(400, 'weak_password')
    u.password_hash = hash_password(body.new)
    keep = getattr(request.state, 'session_id', None)
    db.query(Session).filter(Session.user_id == u.id, Session.id != keep).delete()   # sign out other devices
    mailer.send_password_changed(db, u, client_ip(request))
    db.commit()
    mailer.kick()
    return {'ok': True}
