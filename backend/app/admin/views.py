"""Back office (Chinese). Server-rendered pages under /admin; every form carries a CSRF token."""
import os
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DB

import ipaddress

import segno
from markupsafe import Markup

from .. import fulfill, mailer, pricing, ratelimit, store, totp
from ..config import settings
from ..db import get_db
from ..models import (AuditLog, Device, DiscountCode, HostingRequest, Machine, Order, OutMail, Session, Ticket, TicketMessage, User, now,
                      spec_key)
from ..security import (burn_password_time, check_csrf, check_password, client_ip, csrf_token, current_user, end_session,
                        hash_password, new_session, seal, set_cookie, clear_cookie, unseal)

router = APIRouter(prefix='/admin')
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), 'templates'))
CST = timezone(timedelta(hours=8))
PAGE = 50


class NeedLogin(Exception):
    pass


class NeedTwoStep(Exception):
    pass


class Hidden(Exception):
    """The back office does not exist for addresses outside ADMIN_ALLOW_IPS."""


def ip_allowed(request: Request):
    if not settings.admin_allow_ips:
        return True
    try:
        ip = ipaddress.ip_address(client_ip(request))
    except ValueError:
        return False
    return any(ip in ipaddress.ip_network(n, strict=False) for n in settings.admin_allow_ips)


def admin(request: Request, user: User | None = Depends(current_user), db: DB = Depends(get_db)):
    if not ip_allowed(request):
        raise Hidden()
    if not user or user.role != 'admin':
        raise NeedLogin()
    request.state.admin = user
    request.state.open_tickets = db.execute(select(func.count()).select_from(Ticket).where(Ticket.status == 'open')).scalar_one()
    if settings.admin_require_2fa and not user.totp_enabled and request.url.path not in ('/admin/security', '/admin/logout'):
        raise NeedTwoStep()
    return user


# ---------- template helpers ----------

def _usd(c):
    if c is None:
        return '—'
    sign = '-' if c < 0 else ''
    w, f = divmod(abs(int(c)), 100)
    return '%s$%s.%02d' % (sign, '{:,}'.format(w), f)


def _cny(f):
    if f is None:
        return '—'
    w, r = divmod(int(f), 100)
    return '¥%s.%02d' % ('{:,}'.format(w), r)


def _dt(d, fmt='%Y-%m-%d %H:%M'):
    return d.astimezone(CST).strftime(fmt) if d else '—'


def _size(gb):
    return '%dTB' % (gb // 1024) if gb >= 1024 and gb % 1024 == 0 else '%dGB' % gb


def _spec(o):
    return '%s %s · %d核CPU/%d核GPU · %s · %s' % (o.model, o.chip, o.cpu, o.gpu, _size(o.memory_gb), _size(o.storage_gb))


def _speclabel(k):
    p = k.split('|')
    return '%s %s · %s核CPU/%s核GPU · %s · %s' % (p[0], p[1], p[2], p[3], _size(int(p[4])), _size(int(p[5]))) if len(p) == 6 else k


def _left(d):
    """Time left until d, in words."""
    if not d:
        return ''
    s = int((d - now()).total_seconds())
    if s <= 0:
        return '已超时'
    h, m = divmod(s // 60, 60)
    return '剩 %d 小时 %d 分' % (h, m) if h else '剩 %d 分钟' % m


ACTIONS = {'auto_assign': '自动分配机器', 'manual_assign': '手动分配机器', 'preorder': '无现货转预定', 'renewed': '续费到账',
           'expired': '设备到期', 'released': '自动回收', 'pay_mismatch': '付款金额不符', 'late_payment': '超时后付款',
           'admin_login': '登录后台', 'user_edit': '修改用户资料', 'user_disable': '停用用户', 'user_enable': '恢复用户',
           'user_role': '修改权限', 'user_reset_password': '重置密码', 'user_logout_all': '退出所有登录', 'mark_paid': '手动确认收款',
           'cancel': '取消订单', 'refund': '标记退款', 'order_note': '修改订单备注', 'ai_on': 'AI 标记已开通', 'ai_off': 'AI 改回待开通',
           'device_ends_at': '调整到期时间', 'admin_login_failed_2fa': '后台登录：两步验证失败', 'admin_2fa_on': '开启两步验证',
           'admin_2fa_off': '关闭两步验证', 'admin_logout_others': '退出其他设备', 'device_swap': '更换机器', 'device_release': '手动回收', 'machine_save': '保存机器',
           'machine_delete': '删除机器', 'discount_save': '保存折扣码', 'hosting_update': '处理托管申请', 'settings': '修改设置',
           'ticket_reply': '回复工单', 'ticket_close': '关闭工单', 'ticket_reopen': '重新打开工单'}
ORDER_STATUS = {'unpaid': ('待付款', 'gray'), 'cancelled': ('已取消', 'gray'), 'preorder': ('预定中', 'orange'),
                'delivered': ('已开通', 'green'), 'refunded': ('已退款', 'red')}
DEVICE_STATUS = {'pending': ('待分配', 'orange'), 'active': ('使用中', 'green'), 'expired': ('已到期', 'red'), 'released': ('已回收', 'gray')}
MACHINE_STATUS = {'available': ('空闲', 'green'), 'rented': ('出租中', 'blue'), 'maintenance': ('维护中', 'orange'), 'recycle': ('待清理', 'red')}
HOSTING_STATUS = {'new': ('新申请', 'orange'), 'quoted': ('已报价', 'blue'), 'done': ('已成交', 'green'), 'closed': ('已关闭', 'gray')}
TICKET_STATUS = {'open': ('待处理', 'orange'), 'answered': ('已回复，等客户', 'blue'), 'closed': ('已关闭', 'gray')}
templates.env.filters.update(usd=_usd, cny=_cny, dt=_dt, size=_size, spec=_spec, left=_left, unseal=unseal, speclabel=_speclabel)
templates.env.globals.update(ORDER_STATUS=ORDER_STATUS, DEVICE_STATUS=DEVICE_STATUS, MACHINE_STATUS=MACHINE_STATUS,
                             HOSTING_STATUS=HOSTING_STATUS, TICKET_STATUS=TICKET_STATUS, TICKET_CATEGORY=mailer.CATEGORY_CN, ACTIONS=ACTIONS, PROVIDER={'gpt': 'ChatGPT', 'claude': 'Claude', 'gemini': 'Gemini'})


def render(request: Request, name, **ctx):
    ctx.update(request=request, csrf=csrf_token(request), me=getattr(request.state, 'admin', None),
               flash=ctx.get('flash_now') or request.query_params.get('ok'),
               error=ctx.get('error') or request.query_params.get('err'), nav=ctx.get('nav', ''))
    return templates.TemplateResponse(request, name, ctx)


def back(url, ok=None, err=None):
    frag = ''
    if '#' in url:
        url, frag = url.split('#', 1)
        frag = '#' + frag
    sep = '&' if '?' in url else '?'
    if ok:
        url += sep + 'ok=' + quote(ok)
    elif err:
        url += sep + 'err=' + quote(err)
    return RedirectResponse(url + frag, status_code=303)


async def form(request: Request):
    f = await request.form()
    check_csrf(request, f.get('csrf', ''))
    return {k: (v.strip() if isinstance(v, str) else v) for k, v in f.items()}


def audit(db: DB, request: Request, action, target=None, detail=None):
    actor = getattr(request.state, 'admin', None)
    db.add(AuditLog(actor_id=actor.id if actor else None, action=action, target=target, detail=detail))


def specs_for_select():
    seen = []
    for s in pricing.all_specs():
        k = spec_key(*s)
        if k not in seen:
            seen.append(k)
    return seen


# ---------- sign-in ----------

@router.get('/login', response_class=HTMLResponse)
def login_page(request: Request):
    if not ip_allowed(request):
        raise Hidden()
    return render(request, 'login.html')


@router.post('/login')
async def login(request: Request, db: DB = Depends(get_db)):
    if not ip_allowed(request):
        raise Hidden()
    f = await request.form()
    email = (f.get('email') or '').strip().lower()[:254]
    ip = client_ip(request)
    ratelimit.hit('admin-login:' + ip, 10, 900)
    ratelimit.hit('admin-login-mail:' + email, 20, 3600)
    fail = lambda: render(request, 'login.html', error='邮箱、密码或两步验证码不正确，或该账户没有后台权限。', email=email)
    u = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not u:
        burn_password_time(f.get('password'))
        return fail()
    if u.role != 'admin' or u.status != 'active' or not check_password(u.password_hash, (f.get('password') or '')[:256]):
        return fail()
    if u.totp_enabled:
        step = totp.verify(unseal(u.totp_secret), f.get('otp'), u.totp_last)
        if step is None:
            db.add(AuditLog(actor_id=u.id, action='admin_login_failed_2fa', detail=ip))
            db.commit()
            return fail()
        u.totp_last = step
    token, days = new_session(db, u, request, remember=False)
    db.add(AuditLog(actor_id=u.id, action='admin_login', detail=ip))
    mailer.notify_admin_login(db, u, ip, request.headers.get('user-agent', ''))
    db.commit()
    mailer.kick()
    r = RedirectResponse('/admin/', status_code=303)
    set_cookie(r, token, days)
    return r


@router.post('/logout')
async def logout(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    await form(request)
    end_session(db, request)
    db.commit()
    r = RedirectResponse('/admin/login', status_code=303)
    clear_cookie(r)
    return r


# ---------- two-step sign-in ----------

@router.get('/security', response_class=HTMLResponse)
def security_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    qr = secret = None
    if not me.totp_enabled:
        if not me.totp_secret:
            me.totp_secret = seal(totp.new_secret())
            db.commit()
        secret = unseal(me.totp_secret)
        qr = segno.make(totp.uri(secret, me.email), error='m').svg_inline(scale=5, dark='#1d1d1f', border=2)
    sessions = db.execute(select(Session).where(Session.user_id == me.id, Session.expires_at > now()).order_by(Session.created_at.desc())).scalars().all()
    return render(request, 'security.html', nav='security', qr=Markup(qr) if qr else None, secret=secret, sessions=sessions,
                  required=settings.admin_require_2fa, current=getattr(request.state, 'session_id', None))


@router.post('/security')
async def security_save(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    ratelimit.hit('admin-2fa:%d' % me.id, 10, 900)
    act = f.get('action')
    if act == 'logout_others':
        db.query(Session).filter(Session.user_id == me.id, Session.id != getattr(request.state, 'session_id', '')).delete()
        audit(db, request, 'admin_logout_others', me.email)
        db.commit()
        return back('/admin/security', ok='已退出其他设备上的登录')
    step = totp.verify(unseal(me.totp_secret), f.get('otp'), me.totp_last)
    if step is None:
        return back('/admin/security', err='验证码不正确，请输入验证器 App 里当前显示的 6 位数字')
    me.totp_last = step
    if act == 'enable' and not me.totp_enabled:
        me.totp_enabled = True
        audit(db, request, 'admin_2fa_on', me.email)
        msg = '两步验证已开启，以后登录后台需要输入验证码'
    elif act == 'disable' and me.totp_enabled:
        if settings.admin_require_2fa:
            return back('/admin/security', err='服务器要求所有管理员开启两步验证，不能关闭')
        me.totp_enabled, me.totp_secret = False, None
        audit(db, request, 'admin_2fa_off', me.email)
        msg = '两步验证已关闭'
    else:
        return back('/admin/security', err='未知操作')
    db.commit()
    return back('/admin/', ok=msg) if act == 'enable' else back('/admin/security', ok=msg)


# ---------- dashboard ----------

@router.get('/', response_class=HTMLResponse)
def dashboard(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    t = now()
    day0 = datetime.now(CST).replace(hour=0, minute=0, second=0, microsecond=0)
    paid_today = db.execute(select(func.count(), func.coalesce(func.sum(Order.total_cny), 0))
                            .where(Order.paid_at >= day0, Order.status.in_(('preorder', 'delivered')))).one()
    month0 = day0.replace(day=1)
    paid_month = db.execute(select(func.count(), func.coalesce(func.sum(Order.total_cny), 0))
                            .where(Order.paid_at >= month0, Order.status.in_(('preorder', 'delivered')))).one()
    preorders = db.execute(select(Order).where(Order.status == 'preorder').order_by(Order.deadline_at)).scalars().all()
    expiring = db.execute(select(Device).where(Device.status == 'active', Device.ends_at < t + timedelta(days=7))
                          .order_by(Device.ends_at).limit(20)).scalars().all()
    ai_todo = [d for d in db.execute(select(Device).where(Device.status.in_(('active', 'pending')))).scalars().all()
               if any(a.get('status') != 'active' for a in d.ai or [])]
    stock = db.execute(select(Machine.model, Machine.chip, Machine.cpu, Machine.gpu, Machine.memory_gb, Machine.storage_gb,
                              Machine.status, func.count()).group_by(Machine.model, Machine.chip, Machine.cpu, Machine.gpu,
                                                                     Machine.memory_gb, Machine.storage_gb, Machine.status)).all()
    by_spec = {}
    for r in stock:
        k = spec_key(*r[:6])
        by_spec.setdefault(k, {'spec': '%s %s · %d/%d核 · %s · %s' % (r[0], r[1], r[2], r[3], _size(r[4]), _size(r[5]))})[r[6]] = r[7]
    counts = {
        'users': db.execute(select(func.count()).select_from(User)).scalar_one(),
        'active': db.execute(select(func.count()).select_from(Device).where(Device.status == 'active')).scalar_one(),
        'unpaid': db.execute(select(func.count()).select_from(Order).where(Order.status == 'unpaid')).scalar_one(),
        'hosting': db.execute(select(func.count()).select_from(HostingRequest).where(HostingRequest.status == 'new')).scalar_one(),
        'tickets': request.state.open_tickets,
        'failed_mail': db.execute(select(func.count()).select_from(OutMail).where(OutMail.status == 'failed')).scalar_one(),
    }
    return render(request, 'dashboard.html', nav='home', paid_today=paid_today, paid_month=paid_month, preorders=preorders,
                  expiring=expiring, ai_todo=ai_todo, stock=sorted(by_spec.values(), key=lambda x: x['spec']), counts=counts,
                  epay_ready=store.epay_ready(db), rate=store.rate(db))


# ---------- users ----------

@router.get('/users', response_class=HTMLResponse)
def users(request: Request, q: str = '', status: str = '', page: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(User)
    if q:
        like = '%' + q.strip().lower() + '%'
        stmt = stmt.where(or_(User.email.like(like), User.contact.ilike(like)))
    if status in ('active', 'disabled'):
        stmt = stmt.where(User.status == status)
    if status == 'admin':
        stmt = stmt.where(User.role == 'admin')
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = db.execute(stmt.order_by(User.id.desc()).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    ids = [u.id for u in rows] or [0]
    n_orders = dict(db.execute(select(Order.user_id, func.count()).where(Order.user_id.in_(ids), Order.status.in_(('preorder', 'delivered')))
                               .group_by(Order.user_id)).all())
    n_devices = dict(db.execute(select(Device.user_id, func.count()).where(Device.user_id.in_(ids), Device.status.in_(('active', 'pending')))
                                .group_by(Device.user_id)).all())
    spent = dict(db.execute(select(Order.user_id, func.sum(Order.total_cny)).where(Order.user_id.in_(ids), Order.status.in_(('preorder', 'delivered')))
                            .group_by(Order.user_id)).all())
    return render(request, 'users.html', nav='users', rows=rows, total=total, page=page, pages=max(1, -(-total // PAGE)), q=q,
                  status=status, n_orders=n_orders, n_devices=n_devices, spent=spent)


def _user_page(request, db, u, **extra):
    sessions = db.execute(select(Session).where(Session.user_id == u.id, Session.expires_at > now()).order_by(Session.created_at.desc())).scalars().all()
    return render(request, 'user.html', nav='users', u=u, sessions=sessions, langs=mailer.LANGS,
                  devices=[d for d in u.devices if d.status != 'released'], orders=u.orders[:100], **extra)


@router.get('/users/{uid}', response_class=HTMLResponse)
def user_detail(uid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    u = db.get(User, uid)
    if not u:
        return back('/admin/users', err='用户不存在')
    return _user_page(request, db, u)


@router.post('/users/{uid}')
async def user_update(uid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    u = db.get(User, uid)
    if not u:
        return back('/admin/users', err='用户不存在')
    url = '/admin/users/%d' % uid
    act = f.get('action')
    if act == 'profile':
        u.contact = f.get('contact') or None
        u.note = f.get('note') or None
        if f.get('lang') in mailer.LANGS:
            u.lang = f['lang']
        audit(db, request, 'user_edit', u.email)
    elif act in ('disable', 'enable'):
        if u.id == me.id:
            return back(url, err='不能停用自己的账户')
        u.status = 'disabled' if act == 'disable' else 'active'
        if act == 'disable':
            db.query(Session).filter(Session.user_id == u.id).delete()
        audit(db, request, 'user_' + act, u.email)
    elif act in ('make_admin', 'make_user'):
        if u.id == me.id:
            return back(url, err='不能修改自己的权限')
        u.role = 'admin' if act == 'make_admin' else 'user'
        audit(db, request, 'user_role', u.email, u.role)
    elif act == 'reset_password':
        pw = secrets.token_urlsafe(9)
        u.password_hash = hash_password(pw)
        db.query(Session).filter(Session.user_id == u.id).delete()
        audit(db, request, 'user_reset_password', u.email)
        db.commit()
        db.refresh(u)
        return _user_page(request, db, u, new_pw=pw, flash_now='已重置密码，并已让这个用户在所有设备上退出登录')
    elif act == 'logout_all':
        db.query(Session).filter(Session.user_id == u.id).delete()
        audit(db, request, 'user_logout_all', u.email)
    else:
        return back(url, err='未知操作')
    db.commit()
    return back(url, ok='已保存')


# ---------- orders ----------

@router.get('/orders', response_class=HTMLResponse)
def orders(request: Request, q: str = '', status: str = '', page: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(Order).join(User)
    if q:
        like = '%' + q.strip() + '%'
        stmt = stmt.where(or_(Order.no.ilike(like), User.email.ilike(like), Order.contact.ilike(like)))
    if status in ORDER_STATUS:
        stmt = stmt.where(Order.status == status)
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = db.execute(stmt.order_by(Order.id.desc()).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    return render(request, 'orders.html', nav='orders', rows=rows, total=total, page=page, pages=max(1, -(-total // PAGE)), q=q, status=status)


@router.get('/orders/{no}', response_class=HTMLResponse)
def order_detail(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    o = db.execute(select(Order).where(Order.no == no)).scalar_one_or_none()
    if not o:
        return back('/admin/orders', err='订单不存在')
    free = []
    if o.status == 'preorder':
        free = db.execute(select(Machine).where(Machine.status == 'available', Machine.model == o.model, Machine.chip == o.chip,
                                                Machine.cpu == o.cpu, Machine.gpu == o.gpu, Machine.memory_gb == o.memory_gb,
                                                Machine.storage_gb == o.storage_gb)).scalars().all()
    log = db.execute(select(AuditLog).where(AuditLog.target == o.no).order_by(AuditLog.id.desc())).scalars().all()
    return render(request, 'order.html', nav='orders', o=o, free=free, log=log)


@router.post('/orders/{no}')
async def order_action(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    o = db.execute(select(Order).where(Order.no == no).with_for_update()).scalar_one_or_none()
    if not o:
        return back('/admin/orders', err='订单不存在')
    url = '/admin/orders/' + no
    act = f.get('action')
    if act == 'assign':
        m = db.execute(select(Machine).where(Machine.id == int(f.get('machine_id') or 0)).with_for_update()).scalar_one_or_none()
        if not m or m.spec_key != o.spec_key:
            return back(url, err='请选择配置相同的空闲机器')
        try:
            fulfill.manual_assign(db, o, m, me.id)
        except ValueError:
            return back(url, err='这台机器或这个订单当前不能分配')
    elif act == 'mark_paid':
        if o.status not in ('unpaid', 'cancelled'):
            return back(url, err='只有待付款或已取消的订单可以手动确认收款')
        o.status = 'unpaid'
        fulfill.on_paid(db, o, 'MANUAL-%d' % me.id, {'manual': me.email, 'remark': f.get('remark', '')[:200]})
        audit(db, request, 'mark_paid', o.no, f.get('remark'))
    elif act == 'cancel':
        if o.status != 'unpaid':
            return back(url, err='只有待付款的订单可以取消')
        o.status = 'cancelled'
        audit(db, request, 'cancel', o.no)
    elif act == 'refund':
        if o.status not in ('preorder', 'delivered'):
            return back(url, err='只有已付款的订单可以标记退款')
        o.status = 'refunded'
        if o.kind == 'new' and o.device:
            d = o.device
            if d.machine and d.status in ('active', 'pending', 'expired'):
                d.machine.status = 'recycle'
            d.status = 'released'
        audit(db, request, 'refund', o.no, f.get('remark'))
    elif act == 'note':
        o.note = f.get('note') or None
        audit(db, request, 'order_note', o.no)
    else:
        return back(url, err='未知操作')
    db.commit()
    mailer.kick()
    return back(url, ok='已完成')


# ---------- devices (rentals) ----------

@router.get('/devices', response_class=HTMLResponse)
def devices(request: Request, status: str = 'active', q: str = '', page: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(Device).join(User)
    if status in DEVICE_STATUS:
        stmt = stmt.where(Device.status == status)
    if status == 'ai':
        stmt = stmt.where(Device.status.in_(('active', 'pending')))
    if q:
        like = '%' + q.strip() + '%'
        stmt = stmt.outerjoin(Machine, Device.machine_id == Machine.id).where(or_(User.email.ilike(like), Machine.label.ilike(like), Machine.ip.ilike(like)))
    order = Device.ends_at if status == 'active' else Device.id.desc()
    rows = db.execute(stmt.order_by(order).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    if status == 'ai':
        rows = [d for d in rows if any(a.get('status') != 'active' for a in d.ai or [])]
    total = len(rows) if status == 'ai' else db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    return render(request, 'devices.html', nav='devices', rows=rows, status=status, q=q, page=page, total=total,
                  pages=max(1, -(-total // PAGE)), soon=now() + timedelta(days=7))


@router.get('/devices/{did}', response_class=HTMLResponse)
def device_detail(did: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    d = db.get(Device, did)
    if not d:
        return back('/admin/devices', err='记录不存在')
    swap = db.execute(select(Machine).where(Machine.status == 'available', Machine.model == d.model, Machine.chip == d.chip,
                                            Machine.cpu == d.cpu, Machine.gpu == d.gpu, Machine.memory_gb == d.memory_gb,
                                            Machine.storage_gb == d.storage_gb)).scalars().all()
    renewals = db.execute(select(Order).where(Order.device_id == d.id).order_by(Order.id.desc())).scalars().all()
    return render(request, 'device.html', nav='devices', d=d, swap=swap, renewals=renewals)


@router.post('/devices/{did}')
async def device_action(did: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    d = db.execute(select(Device).where(Device.id == did).with_for_update()).scalar_one_or_none()
    if not d:
        return back('/admin/devices', err='记录不存在')
    url = '/admin/devices/%d' % did
    act = f.get('action')
    if act in ('ai_on', 'ai_off'):
        prov = f.get('provider')
        items = [dict(a) for a in d.ai or []]
        for a in items:
            if a.get('provider') == prov:
                a['status'] = 'active' if act == 'ai_on' else 'pending'
                a['changed_at'] = now().isoformat()
        d.ai = items
        audit(db, request, act, 'device:%d' % d.id, prov)
    elif act == 'ends_at':
        try:
            local = datetime.strptime(f.get('ends_at', ''), '%Y-%m-%dT%H:%M').replace(tzinfo=CST)
        except ValueError:
            return back(url, err='日期格式不正确')
        d.ends_at = local
        if d.status == 'expired' and local > now() and d.machine_id:
            d.status = 'active'
        audit(db, request, 'device_ends_at', 'device:%d' % d.id, local.isoformat())
    elif act == 'swap':
        m = db.execute(select(Machine).where(Machine.id == int(f.get('machine_id') or 0)).with_for_update()).scalar_one_or_none()
        if not m or m.status != 'available' or d.status != 'active':
            return back(url, err='请选择一台空闲机器')
        old = d.machine
        if old:
            old.status = 'maintenance'
        m.status = 'rented'
        d.machine_id = m.id
        d.machine = m
        audit(db, request, 'device_swap', 'device:%d' % d.id, '%s -> %s' % (old.label if old else '-', m.label))
    elif act == 'release':
        if d.machine and d.status != 'released':
            d.machine.status = 'recycle'
        d.status = 'released'
        audit(db, request, 'device_release', 'device:%d' % d.id)
    else:
        return back(url, err='未知操作')
    db.commit()
    return back(url, ok='已保存')


# ---------- machines (inventory) ----------

MACHINE_FIELDS = ('label', 'ip', 'ssh_user', 'uu_code', 'sunlogin_id', 'note')
MACHINE_SECRETS = ('ssh_password', 'uu_password', 'sunlogin_code')


@router.get('/machines', response_class=HTMLResponse)
def machines(request: Request, status: str = '', q: str = '', db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(Machine)
    if status in MACHINE_STATUS:
        stmt = stmt.where(Machine.status == status)
    if q:
        like = '%' + q.strip() + '%'
        stmt = stmt.where(or_(Machine.label.ilike(like), Machine.ip.ilike(like), Machine.chip.ilike(like)))
    rows = db.execute(stmt.order_by(Machine.model, Machine.chip, Machine.id).limit(1000)).scalars().all()
    renter = dict(db.execute(select(Device.machine_id, User.email).join(User).where(Device.status.in_(('active', 'expired')))).all())
    return render(request, 'machines.html', nav='machines', rows=rows, status=status, q=q, renter=renter)


@router.get('/machines/new', response_class=HTMLResponse)
@router.get('/machines/{mid:int}', response_class=HTMLResponse)
def machine_form(request: Request, mid: int | None = None, db: DB = Depends(get_db), me: User = Depends(admin)):
    m = db.get(Machine, mid) if mid else None
    if mid and not m:
        return back('/admin/machines', err='机器不存在')
    dev = db.execute(select(Device).where(Device.machine_id == m.id, Device.status.in_(('active', 'expired')))).scalar_one_or_none() if m else None
    return render(request, 'machine.html', nav='machines', m=m, dev=dev, specs=specs_for_select(),
                  copy=db.get(Machine, int(request.query_params.get('copy'))) if request.query_params.get('copy', '').isdigit() else None)


@router.post('/machines/new')
@router.post('/machines/{mid:int}')
async def machine_save(request: Request, mid: int | None = None, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    m = db.get(Machine, mid) if mid else Machine()
    if mid and not m:
        return back('/admin/machines', err='机器不存在')
    if f.get('action') == 'delete':
        if m.status == 'rented' or db.execute(select(Device.id).where(Device.machine_id == m.id)).first():
            return back('/admin/machines/%d' % m.id, err='这台机器有租用记录，不能删除；可以改成维护中')
        audit(db, request, 'machine_delete', 'machine:%d' % m.id, m.label)
        db.delete(m)
        db.commit()
        return back('/admin/machines', ok='已删除')
    parts = (f.get('spec') or '').split('|')
    if len(parts) != 6 or (f.get('spec') not in specs_for_select() and not mid):
        return back(request.url.path, err='请选择配置')
    if not f.get('label'):
        return back(request.url.path, err='请填写机器编号')
    if m.status == 'rented' and m.spec_key != f['spec']:
        return back(request.url.path, err='出租中的机器不能修改配置')
    m.model, m.chip = parts[0], parts[1]
    m.cpu, m.gpu, m.memory_gb, m.storage_gb = (int(x) for x in parts[2:])
    for k in MACHINE_FIELDS:
        setattr(m, k, f.get(k) or None)
    for k in MACHINE_SECRETS:
        if f.get(k):                       # an empty field keeps the stored secret
            setattr(m, k, seal(f[k]))
        if f.get('clear_' + k):
            setattr(m, k, None)
    st = f.get('status')
    if st in ('available', 'maintenance', 'recycle') and m.status != 'rented':
        m.status = st
    if not mid:
        db.add(m)
    db.flush()
    audit(db, request, 'machine_save', 'machine:%d' % m.id, '%s %s' % (m.label, m.status))
    served = fulfill.serve_preorders(db) if m.status == 'available' else 0
    db.commit()
    mailer.kick()
    msg = '已保存' + ('，并自动开通了 %d 个预定订单' % served if served else '')
    if f.get('again'):
        return back('/admin/machines/new?copy=%d' % m.id, ok=msg)
    return back('/admin/machines/%d' % m.id, ok=msg)


# ---------- discount codes ----------

@router.get('/discounts', response_class=HTMLResponse)
def discount_list(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    rows = db.execute(select(DiscountCode).order_by(DiscountCode.active.desc(), DiscountCode.id.desc())).scalars().all()
    saved = dict(db.execute(select(Order.discount_code, func.sum(Order.discount)).where(Order.status.in_(('preorder', 'delivered')),
                                                                                      Order.discount_code.is_not(None))
                            .group_by(Order.discount_code)).all())
    return render(request, 'discounts.html', nav='discounts', rows=rows, saved=saved, t=now())


@router.get('/discounts/new', response_class=HTMLResponse)
@router.get('/discounts/{did:int}', response_class=HTMLResponse)
def discount_form(request: Request, did: int | None = None, db: DB = Depends(get_db), me: User = Depends(admin)):
    d = db.get(DiscountCode, did) if did else None
    models = [m['model'] for m in pricing.catalog()['mac']]
    terms = [t[0] for t in pricing.catalog()['terms']]
    return render(request, 'discount.html', nav='discounts', d=d, models=models, terms=terms, suggest=secrets.token_hex(3).upper())


def _local_dt(s):
    if not s:
        return None
    return datetime.strptime(s, '%Y-%m-%dT%H:%M').replace(tzinfo=CST)


@router.post('/discounts/new')
@router.post('/discounts/{did:int}')
async def discount_save(request: Request, did: int | None = None, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    d = db.get(DiscountCode, did) if did else DiscountCode()
    url = request.url.path
    code = (f.get('code') or '').upper().replace(' ', '')
    if not code or len(code) > 40 or not all(c.isalnum() or c in '-_' for c in code):
        return back(url, err='折扣码只能包含字母、数字、- 和 _')
    dup = db.execute(select(DiscountCode.id).where(DiscountCode.code == code, DiscountCode.id != (did or 0))).first()
    if dup:
        return back(url, err='这个折扣码已经存在')
    kind = f.get('kind')
    try:
        if kind == 'percent':
            value = int(f.get('value') or 0)
            if not 1 <= value <= 100:
                raise ValueError
        elif kind == 'fixed':
            value = int((Decimal(f.get('value') or '0') * 100).to_integral_value())
            if value <= 0:
                raise ValueError
        else:
            raise ValueError
        d.starts_at, d.ends_at = _local_dt(f.get('starts_at')), _local_dt(f.get('ends_at'))
        d.min_months = int(f.get('min_months') or 1)
        d.max_uses = int(f['max_uses']) if f.get('max_uses') else None
        d.per_user = int(f['per_user']) if f.get('per_user') else None
    except (ValueError, InvalidOperation):
        return back(url, err='请检查折扣数值、日期和次数')
    d.code, d.kind, d.value = code, kind, value
    d.model = f.get('model') or None
    d.new_orders_only = bool(f.get('new_orders_only'))
    d.active = bool(f.get('active'))
    d.note = f.get('note') or None
    if not did:
        db.add(d)
    db.flush()
    audit(db, request, 'discount_save', d.code, '%s %s' % (kind, value))
    db.commit()
    return back('/admin/discounts', ok='已保存折扣码 ' + d.code)


# ---------- hosting requests ----------

@router.get('/hosting', response_class=HTMLResponse)
def hosting(request: Request, status: str = '', db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(HostingRequest)
    if status in HOSTING_STATUS:
        stmt = stmt.where(HostingRequest.status == status)
    rows = db.execute(stmt.order_by(HostingRequest.id.desc()).limit(300)).scalars().all()
    return render(request, 'hosting.html', nav='hosting', rows=rows, status=status)


@router.post('/hosting/{hid}')
async def hosting_update(hid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    r = db.get(HostingRequest, hid)
    if not r:
        return back('/admin/hosting', err='申请不存在')
    if f.get('status') in HOSTING_STATUS:
        r.status = f['status']
    r.admin_note = f.get('admin_note') or None
    audit(db, request, 'hosting_update', 'hosting:%d' % hid, r.status)
    db.commit()
    return back('/admin/hosting#h%d' % hid, ok='已保存')


# ---------- support tickets ----------

@router.get('/tickets', response_class=HTMLResponse)
def tickets(request: Request, status: str = 'open', q: str = '', db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(Ticket).join(User, Ticket.user_id == User.id)
    if status in TICKET_STATUS:
        stmt = stmt.where(Ticket.status == status)
    q = q.strip()
    if q:
        like = '%' + q.replace('%', '').replace('_', '') + '%'
        stmt = stmt.where(or_(Ticket.no.ilike(like), User.email.ilike(like)))
    rows = db.execute(stmt.order_by(Ticket.updated_at.desc()).limit(300)).scalars().all()
    counts = dict(db.execute(select(Ticket.status, func.count()).group_by(Ticket.status)).all())
    return render(request, 'tickets.html', nav='tickets', rows=rows, status=status, q=q, counts=counts)


@router.get('/tickets/{no}', response_class=HTMLResponse)
def ticket(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    t = db.execute(select(Ticket).where(Ticket.no == no)).scalar_one_or_none()
    if not t:
        return back('/admin/tickets', err='工单不存在')
    others = db.execute(select(Ticket).where(Ticket.user_id == t.user_id, Ticket.id != t.id)
                        .order_by(Ticket.updated_at.desc()).limit(8)).scalars().all()
    staff = {m.author_id for m in t.messages if m.staff and m.author_id}
    names = {u.id: u.email for u in db.execute(select(User).where(User.id.in_(staff))).scalars()} if staff else {}
    return render(request, 'ticket.html', nav='tickets', t=t, others=others, names=names)


@router.post('/tickets/{no}')
async def ticket_update(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    t = db.execute(select(Ticket).where(Ticket.no == no).with_for_update()).scalar_one_or_none()
    if not t:
        return back('/admin/tickets', err='工单不存在')
    action = f.get('action')
    if action == 'reply':
        body = (f.get('body') or '').replace('\r\n', '\n').strip()
        if len(body) < 2:
            return back('/admin/tickets/' + t.no, err='请先写好回复内容')
        t.messages.append(TicketMessage(staff=True, author_id=me.id, body=body[:8000]))
        t.status = 'closed' if f.get('close') else 'answered'
        t.updated_at = now()
        mailer.send_ticket_reply(t, body[:8000])
        audit(db, request, 'ticket_reply', 'ticket:' + t.no, '回复后关闭' if f.get('close') else None)
        msg = '已回复，客户会收到邮件'
    elif action == 'close':
        t.status = 'closed'
        t.updated_at = now()
        audit(db, request, 'ticket_close', 'ticket:' + t.no)
        msg = '已关闭工单'
    elif action == 'reopen':
        t.status = 'open'
        t.updated_at = now()
        audit(db, request, 'ticket_reopen', 'ticket:' + t.no)
        msg = '已重新打开'
    else:
        return back('/admin/tickets/' + t.no, err='未知操作')
    db.commit()
    mailer.kick()
    return back('/admin/tickets/' + t.no, ok=msg)


# ---------- settings, mail, audit ----------

@router.get('/settings', response_class=HTMLResponse)
def settings_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    vals = {k: store.get(db, k) for k in store.DEFAULTS if k != 'epay_key'}
    return render(request, 'settings.html', nav='settings', v=vals, has_key=bool(store.get(db, 'epay_key')),
                  notify=settings.site_url + '/api/pay/notify', dev=settings.dev_mode, smtp=bool(settings.smtp_host),
                  admin_email=settings.admin_email)


@router.post('/settings')
async def settings_save(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    try:
        r = Decimal(f.get('rate') or '').quantize(Decimal('0.0001'))
        if not Decimal('1') <= r <= Decimal('20'):
            raise InvalidOperation
        r = r.normalize() if r != r.to_integral() else r.quantize(Decimal('0.01'))
        if r.as_tuple().exponent > -2:
            r = r.quantize(Decimal('0.01'))
    except InvalidOperation:
        return back('/admin/settings', err='汇率请填写 1 到 20 之间的数字，例如 7.20')
    store.put(db, 'rate', str(r))
    gw = f.get('epay_gateway') or ''
    if gw and not gw.startswith('https://') and not settings.dev_mode:
        return back('/admin/settings', err='支付网关地址需要以 https:// 开头')
    store.put(db, 'epay_gateway', gw)
    store.put(db, 'epay_pid', f.get('epay_pid'))
    store.put(db, 'epay_key', f.get('epay_key'))
    store.put(db, 'pay_alipay', '1' if f.get('pay_alipay') else '0')
    store.put(db, 'pay_wxpay', '1' if f.get('pay_wxpay') else '0')
    store.put(db, 'site_name', f.get('site_name') or 'macyun')
    audit(db, request, 'settings', None, 'rate=%s gateway=%s pid=%s' % (r, gw, f.get('epay_pid')))
    db.commit()
    return back('/admin/settings', ok='设置已保存')


@router.get('/mail', response_class=HTMLResponse)
def mail(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    rows = db.execute(select(OutMail).order_by(OutMail.id.desc()).limit(200)).scalars().all()
    return render(request, 'mail.html', nav='mail', rows=rows)


@router.post('/mail/{mid}/retry')
async def mail_retry(mid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    await form(request)
    m = db.get(OutMail, mid)
    if m and m.status == 'failed':
        m.status, m.attempts = 'queued', 0
        db.commit()
        mailer.kick()
    return back('/admin/mail', ok='已重新排队')


@router.get('/audit', response_class=HTMLResponse)
def audit_log(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    rows = db.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(300)).scalars().all()
    return render(request, 'audit.html', nav='audit', rows=rows)
