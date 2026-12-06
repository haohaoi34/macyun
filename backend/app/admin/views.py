"""Back office (Chinese). Server-rendered pages under /admin; every form carries a CSRF token."""
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import column, func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session as DB

import ipaddress

import segno
from markupsafe import Markup

from .. import agent_pairing, billing, fleet, fulfill, guest, health, mailer, notify, payments, pricing, ratelimit, store, totp
from ..config import settings
from ..db import get_db
from ..models import (ApiApplication, ApiKey, AuditLog, BalanceTxn, CardOrder, Device, DiscountCode, FinancialApproval, HostingRequest,
                      Machine, Order, PaymentReceipt, Session, Setting, TgMessage, TgRecipient, Ticket, TicketMessage, TopUp, User, now, spec_key)
from ..security import (ADMIN_COOKIE, burn_password_time, check_csrf, check_password, clear_admin_cookie, client_ip, csrf_token,
                        current_admin_session, end_session, new_admin_session, seal, set_admin_cookie, unseal)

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


class ScreenOnly(Exception):
    """A wall-screen account (role "screen") asked for anything but the operations screen."""


# What a read-only wall-screen account may open: the screen, its data, signing out and setting up its authenticator.
SCREEN_PATHS = ('/admin/screen', '/admin/api/screen', '/admin/logout', '/admin/security')


def ip_in(ip, nets):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    for n in nets:
        try:
            if a in ipaddress.ip_network(n, strict=False):
                return True
        except ValueError:
            continue
    return False


def screen_ips(u: User):
    return [x.strip() for x in (u.admin_ips or '').replace('\n', ',').split(',') if x.strip()]


def screen_ip_ok(request: Request, u: User):
    """Wall-screen accounts only work from the addresses written on them (and never without any)."""
    return bool(screen_ips(u)) and ip_in(client_ip(request), screen_ips(u))


def ip_allowed(request: Request):
    if not settings.admin_allow_ips:
        return True
    try:
        ip = ipaddress.ip_address(client_ip(request))
    except ValueError:
        return False
    return any(ip in ipaddress.ip_network(n, strict=False) for n in settings.admin_allow_ips)


def admin(request: Request, db: DB = Depends(get_db)):
    """The signed-in admin. Only a back-office session counts (never a website sign-in), and once the admin uses an
    authenticator, only a session that was opened with its code."""
    if not ip_allowed(request):
        raise Hidden()
    s = current_admin_session(request, db)
    if not s:
        raise NeedLogin()
    user = s.user
    if user.admin_role not in ROLES:
        raise HTTPException(403, '后台角色无效')
    if user.totp_enabled and not s.mfa:
        db.delete(s)                                  # opened before the authenticator was set up: sign in again
        db.commit()
        raise NeedLogin()
    if user.admin_role == 'screen':
        if not screen_ip_ok(request, user):
            db.delete(s)                              # the TV was moved, or the cookie was copied elsewhere
            db.commit()
            raise NeedLogin()
        if not request.url.path.startswith(SCREEN_PATHS):
            raise ScreenOnly()
    request.state.admin = user
    request.state.admin_session = s
    request.state.db = db
    request.state.open_tickets = db.execute(select(func.count()).select_from(Ticket).where(Ticket.status == 'open')).scalar_one()
    request.state.api_pending = db.execute(select(func.count()).select_from(ApiApplication).where(ApiApplication.status == 'pending')).scalar_one()
    request.state.card_waiting = db.execute(select(func.count()).select_from(CardOrder).where(CardOrder.status == 'preorder')).scalar_one()
    if settings.admin_require_2fa and not user.totp_enabled and request.url.path not in ('/admin/security', '/admin/logout'):
        raise NeedTwoStep()
    return user


STEP_UP = timedelta(minutes=5)


def verified(request: Request):
    s = getattr(request.state, 'admin_session', None)
    return bool(s and s.verified_until and s.verified_until > now())


def step_up(request: Request, f, me: User):
    """Money and security actions need the authenticator code again, so a session left open on a computer is not
    enough to move money. One correct code covers this session's next 5 minutes (like "sudo"), so several actions in
    a row need one code. Returns an error message, or None when allowed (an admin without an authenticator is only
    possible in a development setup)."""
    if not me.totp_enabled:
        return '请先在「账户安全」开启两步验证' if settings.admin_require_2fa else None
    if verified(request):
        return None
    db = DB.object_session(me)
    db.refresh(me, attribute_names=['totp_secret', 'totp_last'], with_for_update=True)
    step = totp.verify(unseal(me.totp_secret), f.get('otp'), me.totp_last)
    if step is None:
        return '这个操作需要验证码：请输入验证器 App 里新出现的 6 位数字（同一个验证码不能用两次）'
    me.totp_last = step
    request.state.admin_session.verified_until = now() + STEP_UP
    return None


ROLES = {'owner': '超级管理员', 'finance': '财务', 'ops': '运维', 'support': '客服', 'screen': '大屏（只读）'}
# Who may do what. money: payments, refunds, balances, discounts, credit, giving machines; fleet: machines and the
# agents; owner: payment and Telegram settings, agent settings, internal audit, and staff identities.
AREAS = {'money': {'owner', 'finance'}, 'fleet': {'owner', 'ops'}, 'assign': {'owner', 'ops', 'finance'}, 'owner': {'owner'},
         'support': {'owner', 'finance', 'ops', 'support'}}


def role_of(u: User):
    return u.admin_role if u.admin_role in ROLES else 'unassigned'


def require_area(me: User, area):
    if role_of(me) not in AREAS[area]:
        raise HTTPException(403, '后台权限不足')


def deny(me: User, area):
    """An error message when this admin's role may not do this, else None."""
    if role_of(me) in AREAS[area]:
        return None
    return '你的后台角色是「%s」，不能做这个操作。需要的话请超级管理员调整你的角色。' % ROLES.get(role_of(me), '未分配')


def alarm(db: DB, request: Request, text):
    """A Telegram security message about something an admin just did."""
    me = getattr(request.state, 'admin', None)
    notify.security(db, '%s\n操作人：%s · IP %s' % (text, notify.e(me.email if me else '?'), notify.e(client_ip(request))))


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
    if h >= 48:
        return '剩 %d 天 %d 小时' % divmod(h, 24)
    return '剩 %d 小时 %d 分' % (h, m) if h else '剩 %d 分钟' % m


def _hours_left(d):
    return (d - now()).total_seconds() / 3600 if d else None


ACTIONS = {'guest_moved': '改提货邮箱', 'guest_claimed': '免注册的邮箱注册了账户',
           'card_product': '修改点卡商品', 'card_sku': '修改点卡规格', 'card_import': '导入卡密', 'card_batch_void': '作废一批卡密',
           'card_reveal': '客户查看卡密', 'card_reveal_admin': '后台查看卡密', 'card_refund': '点卡退款', 'card_replace': '点卡换卡',
           'card_mark_paid': '点卡手动确认收款', 'card_cancel': '取消点卡订单', 'card_note': '修改点卡订单备注',
           'mail_prefs': '客户修改邮件设置', 'mail_unsubscribe': '客户退订邮件', 'mail_suppress': '停止给地址发邮件',
           'mail_unsuppress': '恢复给地址发邮件', 'mail_test': '发送测试邮件', 'mail_retry': '重发邮件', 'auto_assign': '自动分配机器', 'manual_assign': '手动分配机器', 'preorder': '无现货转预定', 'renewed': '续费到账',
           'expired': '设备到期', 'released': '自动回收', 'pay_mismatch': '付款金额不符', 'late_payment': '超时后付款',
           'admin_login': '登录后台', 'user_edit': '修改用户资料', 'user_disable': '停用用户', 'user_enable': '恢复用户',
           'user_role': '修改权限', 'user_reset_password': '重置密码', 'user_logout_all': '退出所有登录', 'mark_paid': '手动确认收款',
           'cancel': '取消订单', 'refund': '标记退款', 'order_note': '修改订单备注', 'ai_on': 'AI 标记已开通', 'ai_off': 'AI 改回待开通',
           'device_ends_at': '调整到期时间', 'admin_login_failed_2fa': '后台登录：两步验证失败', 'admin_2fa_on': '开启两步验证',
           'admin_2fa_off': '关闭两步验证', 'admin_logout_others': '退出其他设备', 'device_swap': '更换机器', 'device_release': '手动回收', 'machine_save': '保存机器',
           'machine_delete': '删除机器', 'discount_save': '保存折扣码', 'hosting_update': '处理托管申请', 'settings': '修改设置',
           'ticket_reply': '回复工单', 'ticket_close': '关闭工单', 'ticket_reopen': '重新打开工单', 'refund_balance': '退款到余额',
           'balance_adjust': '调整余额', 'credit_limit': '设置欠费额度', 'topup_paid': '充值到账', 'topup_mark_paid': '手动确认充值',
           'overdue': '客户欠费逾期', 'api_approve': '批准 API 申请', 'api_reject': '拒绝 API 申请', 'api_suspend': '停用 API 权限',
           'api_restore': '恢复 API 权限', 'api_key_revoke': '吊销 API 密钥', 'pay_unknown': '收到未知订单的付款回调',
           'tg_settings': '修改 Telegram 设置', 'tg_recipient': '修改 Telegram 接收人', 'api_key_create': '客户创建 API 密钥',
           'machine_wiped': '机器已重装并更换密码', 'reveal_secrets': '查看机器密码', 'reconcile': '对账不平', 'audit_export': '导出操作日志',
           'agent_register': '代理登记', 'agent_spec': '代理识别出配置', 'agent_ip': '代理上报的公网地址变了', 'agent_listed': '初始化完成自动上架', 'machine_job': '下发机器任务',
           'machine_unbind': '解除代理绑定', 'fleet_settings': '修改代理设置', 'fleet_key': '更换登记密钥', 'job_cancel': '取消机器任务',
           'user_discount': '修改客户专属折扣', 'admin_role': '修改后台角色', 'give_machine': '后台直接分配机器', 'auto_renewed': '自动续费', 'auto_renew_on': '客户开启自动续费',
           'auto_renew_off': '客户关闭自动续费',
           'customer_reboot': '客户自助重启', 'customer_reset': '客户自助重置', 'machine_spare': '设置备用机',
           'prices_edit': '修改价格', 'prices_reset': '价格恢复为文件', 'ops_settings': '修改运营设置', 'report_export': '导出报表',
           'webhook_create': '客户添加 Webhook', 'webhook_delete': '删除 Webhook', 'webhook_disabled': 'Webhook 连续失败被停用',
           'webhook_disable': '后台停用 Webhook', 'webhook_enable': '后台启用 Webhook', 'screen_ips': '修改大屏账号的地址',
           'screen_ip_refused': '大屏账号从未登记的地址登录', 'user_2fa_on': '客户开启两步验证', 'user_2fa_off': '客户关闭两步验证',
           'user_2fa_failed': '客户两步验证码错误', 'user_2fa_codes': '客户换了新的恢复码', 'user_2fa_reset': '客服关闭客户的两步验证'}
PAY_METHOD = {'alipay': '支付宝', 'usdt': 'USDT', 'balance': '账户余额', 'wxpay': '微信支付', 'manual': '后台分配'}
TXN_KIND = {'topup': ('充值', 'green'), 'charge': ('扣款', 'blue'), 'refund': ('退款', 'orange'), 'adjust': ('人工调整', 'gray')}
TOPUP_STATUS = {'unpaid': ('待付款', 'gray'), 'paid': ('已到账', 'green'), 'cancelled': ('已取消', 'gray')}
API_STATUS = {'none': ('未申请', 'gray'), 'pending': ('待审核', 'orange'), 'approved': ('已开通', 'green'), 'rejected': ('未通过', 'red'),
              'suspended': ('已停用', 'red')}
VOLUME = {'1-5': '1–5 台', '6-20': '6–20 台', '21-100': '21–100 台', '100+': '100 台以上'}
ORDER_STATUS = {'unpaid': ('待付款', 'gray'), 'cancelled': ('已取消', 'gray'), 'preorder': ('预定中', 'orange'),
                'delivered': ('已开通', 'green'), 'refunded': ('已退款', 'red')}
DEVICE_STATUS = {'pending': ('待分配', 'orange'), 'active': ('使用中', 'green'), 'expired': ('已到期', 'red'), 'released': ('已回收', 'gray')}
MACHINE_STATUS = {'available': ('空闲', 'green'), 'rented': ('出租中', 'blue'), 'setup': ('初始化中', 'orange'), 'maintenance': ('维护中', 'orange'),
                  'recycle': ('待清理', 'red')}
HOSTING_STATUS = {'new': ('新申请', 'orange'), 'quoted': ('已报价', 'blue'), 'done': ('已成交', 'green'), 'closed': ('已关闭', 'gray')}
TICKET_STATUS = {'open': ('待处理', 'orange'), 'answered': ('已回复，等客户', 'blue'), 'closed': ('已关闭', 'gray')}
templates.env.filters.update(usd=_usd, cny=_cny, dt=_dt, size=_size, spec=_spec, left=_left, hours_left=_hours_left, unseal=unseal, speclabel=_speclabel)
templates.env.globals.update(ROLES=ROLES, role_of=role_of, PAY_METHOD=PAY_METHOD, TXN_KIND=TXN_KIND, TOPUP_STATUS=TOPUP_STATUS, API_STATUS=API_STATUS, VOLUME=VOLUME,
                             TG_EVENTS=notify.EVENTS)
templates.env.globals.update(ORDER_STATUS=ORDER_STATUS, DEVICE_STATUS=DEVICE_STATUS, MACHINE_STATUS=MACHINE_STATUS,
                             HOSTING_STATUS=HOSTING_STATUS, TICKET_STATUS=TICKET_STATUS, TICKET_CATEGORY=mailer.CATEGORY_CN, ACTIONS=ACTIONS, PROVIDER={'gpt': 'ChatGPT', 'claude': 'Claude', 'gemini': 'Gemini'})


STATIC = os.path.join(os.path.dirname(__file__), 'static')
_versions = {}


def static_url(name):
    """/admin/static/<name>?v=<first 10 hex of its sha256>: browsers cache it for a year and fetch a changed file at once."""
    if name not in _versions or settings.dev_mode:
        import hashlib
        try:
            _versions[name] = hashlib.sha256(open(os.path.join(STATIC, name), 'rb').read()).hexdigest()[:10]
        except OSError:
            _versions[name] = '0'
    return '/admin/static/%s?v=%s' % (name, _versions[name])


def _todo_counts(request: Request):
    """For the bell in the header: uses the page's own database session."""
    from .. import console
    db = getattr(request.state, 'db', None)
    if db is None:
        return {'critical': 0, 'total': 0}
    try:
        return console.todo_counts(db)
    except Exception:
        return {'critical': 0, 'total': 0}


templates.env.globals.update(static_url=static_url, todo_counts=_todo_counts)


def render(request: Request, name, **ctx):
    ctx.update(request=request, csrf=csrf_token(request), me=getattr(request.state, 'admin', None), verified=verified(request), now=now(),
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
    ratelimit.hit('admin-login:' + ratelimit.ip_key(ip), 10, 900)
    ratelimit.hit('admin-login-mail:' + email, 20, 3600)
    fail = lambda: render(request, 'login.html', error='邮箱、密码或两步验证码不正确，或该账户没有后台权限。', email=email)
    u = db.execute(select(User).where(User.email == email).with_for_update()).scalar_one_or_none()
    if not u:
        burn_password_time(f.get('password'))
        return fail()
    if u.role != 'admin' or u.admin_role not in ROLES or u.status != 'active' or not check_password(u.password_hash, (f.get('password') or '')[:256]):
        return fail()
    if u.admin_role == 'screen' and not screen_ip_ok(request, u):
        db.add(AuditLog(actor_id=u.id, action='screen_ip_refused', detail=ip))
        notify.security(db, '<b>大屏账号从未登记的地址登录，已拒绝</b>\n账户：%s · IP %s' % (notify.e(u.email), notify.e(ip)))
        db.commit()
        return render(request, 'login.html', error='这是大屏专用账号，只能在登记过的网络里登录。请让超级管理员在用户页面添加这个地址。', email=email)
    mfa = False
    if u.totp_enabled:
        step = totp.verify(unseal(u.totp_secret), f.get('otp'), u.totp_last)
        if step is None:
            db.add(AuditLog(actor_id=u.id, action='admin_login_failed_2fa', detail=ip))
            notify.security(db, '<b>后台登录：两步验证码错误</b>\n账户：%s · IP %s\n密码是对的，如果不是你本人，请立即改密码。' % (
                notify.e(u.email), notify.e(ip)))
            db.commit()
            return fail()
        u.totp_last = step
        mfa = True
        # back-office sessions of this admin that never showed a code are no longer of any use
        db.query(Session).filter(Session.user_id == u.id, Session.kind == 'admin', Session.mfa.is_(False)).delete()
    token = new_admin_session(db, u, request, mfa=mfa)
    db.add(AuditLog(actor_id=u.id, action='admin_login', detail=ip))
    mailer.notify_admin_login(db, u, ip, request.headers.get('user-agent', ''))
    notify.security(db, '<b>后台登录</b>\n账户：%s · IP %s' % (notify.e(u.email), notify.e(ip)))
    db.commit()
    mailer.kick()
    r = RedirectResponse('/admin/', status_code=303)
    set_admin_cookie(r, token)
    return r


@router.post('/logout')
async def logout(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    await form(request)
    end_session(db, request, ADMIN_COOKIE)
    db.commit()
    r = RedirectResponse('/admin/login', status_code=303)
    clear_admin_cookie(r)
    return r


# ---------- two-step sign-in ----------

@router.get('/security', response_class=HTMLResponse)
def security_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    qr = secret = None
    db.refresh(me, with_for_update=True)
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
    db.refresh(me, with_for_update=True)
    step = totp.verify(unseal(me.totp_secret), f.get('otp'), me.totp_last)
    if step is None:
        return back('/admin/security', err='验证码不正确，请输入验证器 App 里当前显示的 6 位数字')
    me.totp_last = step
    if act == 'enable' and not me.totp_enabled:
        me.totp_enabled = True
        request.state.admin_session.mfa = True          # this session has now shown a code
        # every other session of this admin was opened without a code: end them
        db.query(Session).filter(Session.user_id == me.id, Session.id != request.state.admin_session.id).delete()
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


# ---------- money received (used by the overview and reports) ----------

def _cash(db: DB, since):
    """Money received since a time: Alipay in CNY and USDT in USD, from orders, card orders and top-ups; plus sales
    (every paid order and card order, whatever paid it, balance included)."""
    paid = Order.status.in_(('preorder', 'delivered'))
    orders = db.execute(select(func.count(), func.coalesce(func.sum(Order.total), 0)).where(Order.paid_at >= since, paid)).one()
    def by(model, cny_col, usd_col, method, extra):
        return db.execute(select(func.coalesce(func.sum(cny_col), 0), func.coalesce(func.sum(usd_col), 0))
                          .where(model.paid_at >= since, model.pay_method == method, extra)).one()
    a1, u1 = by(Order, Order.total_cny, Order.total, 'alipay', paid), by(Order, Order.total_cny, Order.total, 'usdt', paid)
    a2, u2 = by(TopUp, TopUp.amount_cny, TopUp.amount, 'alipay', TopUp.status == 'paid'), by(TopUp, TopUp.amount_cny, TopUp.amount, 'usdt', TopUp.status == 'paid')
    cpaid = CardOrder.status.in_(('preorder', 'delivered'))
    cards = db.execute(select(func.count(), func.coalesce(func.sum(CardOrder.total), 0)).where(CardOrder.paid_at >= since, cpaid)).one()
    a3, u3 = by(CardOrder, CardOrder.total_cny, CardOrder.total, 'alipay', cpaid), by(CardOrder, CardOrder.total_cny, CardOrder.total, 'usdt', cpaid)
    return {'orders': orders[0] + cards[0], 'sales': orders[1] + cards[1], 'card_orders': cards[0], 'card_sales': cards[1],
            'alipay_cny': a1[0] + a2[0] + a3[0], 'usdt': u1[1] + u2[1] + u3[1]}


# ---------- users ----------

@router.get('/users', response_class=HTMLResponse)
def users(request: Request, q: str = '', status: str = '', page: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(User)
    if q:
        like = '%' + q.strip().lower() + '%'
        stmt = stmt.where(or_(User.email.like(like), User.contact.ilike(like)))
    if status in ('active', 'disabled', 'guest'):
        stmt = stmt.where(User.status == status)
    if status == 'admin':
        stmt = stmt.where(User.role == 'admin')
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = db.execute(stmt.order_by(User.id.desc()).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    ids = [u.id for u in rows] or [0]
    n_orders = dict(db.execute(select(Order.user_id, func.count()).where(Order.user_id.in_(ids), Order.status.in_(('preorder', 'delivered')))
                               .group_by(Order.user_id)).all())
    n_cards = dict(db.execute(select(CardOrder.user_id, func.count()).where(CardOrder.user_id.in_(ids), CardOrder.status.in_(('preorder', 'delivered')))
                              .group_by(CardOrder.user_id)).all())
    n_devices = dict(db.execute(select(Device.user_id, func.count()).where(Device.user_id.in_(ids), Device.status.in_(('active', 'pending')))
                                .group_by(Device.user_id)).all())
    # Spent: US cents, net of refunds, Macs and cards together (an amount in CNY exists only for Alipay payments).
    spent = {}
    for cls in (Order, CardOrder):
        for uid, v in db.execute(select(cls.user_id, func.sum(cls.total - func.coalesce(cls.refund_amount, 0)))
                                 .where(cls.user_id.in_(ids), cls.paid_at.is_not(None)).group_by(cls.user_id)).all():
            spent[uid] = spent.get(uid, 0) + int(v or 0)
    return render(request, 'users.html', nav='users', rows=rows, total=total, page=page, pages=max(1, -(-total // PAGE)), q=q,
                  status=status, n_orders=n_orders, n_cards=n_cards, n_devices=n_devices, spent=spent)


def _user_page(request, db, u, **extra):
    role = role_of(request.state.admin)
    financial = role in AREAS['money']
    sessions = (db.execute(select(Session).where(Session.user_id == u.id, Session.expires_at > now())
                           .order_by(Session.created_at.desc()).limit(10)).scalars().all() if role == 'owner' else [])
    txns = (db.execute(select(BalanceTxn).where(BalanceTxn.user_id == u.id)
                       .order_by(BalanceTxn.id.desc()).limit(100)).scalars().all() if financial else [])
    keys = (db.execute(select(ApiKey).where(ApiKey.user_id == u.id).order_by(ApiKey.id.desc())).scalars().all() if role == 'owner' else [])
    apps = (db.execute(select(ApiApplication).where(ApiApplication.user_id == u.id).order_by(ApiApplication.id.desc())
                       .limit(5)).scalars().all() if role == 'owner' else [])
    give = (db.execute(select(Machine).where(fleet.deliverable(db)).order_by(Machine.model, Machine.chip, Machine.label))
            .scalars().all() if financial else [])
    from .. import console, twostep
    card_orders = (db.execute(select(CardOrder).where(CardOrder.user_id == u.id).order_by(CardOrder.id.desc()).limit(100))
                   .scalars().all() if financial else [])
    return render(request, 'user.html', nav='users', u=u, sessions=sessions, langs=mailer.LANGS,
                  wallet=billing.state(db, u) if financial else None, txns=txns, give=give, keys=keys, apps=apps,
                  devices=[d for d in u.devices if d.status != 'released'], orders=u.orders[:100], card_orders=card_orders,
                  events=console.user_timeline(db, u, financial=financial, audit=role == 'owner'),
                  recovery_left=twostep.recovery_left(u) if role == 'owner' else None, **extra)


def _cents(text, allow_negative=False):
    """'19.90' -> 1990. None for anything else."""
    try:
        v = Decimal((text or '').replace(',', '').replace('$', '').strip())
        if not v.is_finite() or abs(v) > 1000000 or v != v.quantize(Decimal('0.01')) or (v < 0 and not allow_negative):
            return None
    except InvalidOperation:
        return None
    return int(v * 100)


@router.get('/users/{uid}', response_class=HTMLResponse)
def user_detail(uid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    u = db.get(User, uid)
    if not u:
        return back('/admin/users', err='用户不存在')
    if u.role == 'admin' and u.id != me.id:
        require_area(me, 'owner')
    return _user_page(request, db, u)


@router.post('/users/{uid}')
async def user_update(uid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    u = db.get(User, uid, with_for_update=True)
    if not u:
        return back('/admin/users', err='用户不存在')
    url = '/admin/users/%d' % uid
    act = f.get('action')
    if act == 'reset_password':
        return back(url, err='客户应通过登录页找回密码。后台管理员请使用服务器恢复流程。')
    if u.role == 'admin':
        require_area(me, 'owner')
    bad = deny(me, 'money' if act in ('adjust', 'credit', 'discount', 'give_machine')
               else 'owner' if act in ('make_admin', 'make_user', 'set_role', 'screen_ips', 'api_suspend', 'api_restore', 'revoke_key')
               else 'support')
    if bad:
        return back(url, err=bad)
    if u.role == 'admin' or act in ('adjust', 'credit', 'make_admin', 'make_user', 'discount', 'give_machine', 'set_role',
                                    'screen_ips', 'reset_2fa', 'api_suspend', 'api_restore', 'revoke_key'):
        bad = step_up(request, f, me)
        if bad:
            return back(url + ('#wallet' if act in ('adjust', 'credit') else ''), err=bad)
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
            db.query(ApiKey).filter(ApiKey.user_id == u.id, ApiKey.revoked_at.is_(None)).update({ApiKey.revoked_at: now()})
        audit(db, request, 'user_' + act, u.email)
    elif act in ('make_admin', 'make_user'):
        if u.id == me.id:
            return back(url, err='不能修改自己的权限')
        u.role = 'admin' if act == 'make_admin' else 'user'
        u.admin_role = 'support' if act == 'make_admin' else None
        db.query(Session).filter(Session.user_id == u.id).delete()     # new rights take effect at the next sign-in
        db.query(ApiKey).filter(ApiKey.user_id == u.id, ApiKey.revoked_at.is_(None)).update({ApiKey.revoked_at: now()})
        audit(db, request, 'user_role', u.email, u.role)
        alarm(db, request, '<b>%s</b>\n账户：%s' % ('设为管理员' if act == 'make_admin' else '取消管理员', notify.e(u.email)))
    elif act == 'logout_all':
        db.query(Session).filter(Session.user_id == u.id).delete()
        audit(db, request, 'user_logout_all', u.email)
    elif act == 'screen_ips':
        if u.role != 'admin' or u.admin_role != 'screen':
            return back(url, err='只有「大屏（只读）」角色的账号需要登记地址')
        nets = [x.strip() for x in re.split(r'[\s,，]+', f.get('admin_ips') or '') if x.strip()]
        for n in nets:
            try:
                ipaddress.ip_network(n, strict=False)
            except ValueError:
                return back(url + '#screen', err='「%s」不是 IP 地址或网段，例如 203.0.113.10 或 203.0.113.0/24' % n[:40])
        if len(nets) > 20:
            return back(url + '#screen', err='最多登记 20 个地址')
        u.admin_ips = ','.join(nets) or None
        db.query(Session).filter(Session.user_id == u.id).delete()
        audit(db, request, 'screen_ips', u.email, u.admin_ips or '（清空）')
        alarm(db, request, '<b>修改大屏账号的地址</b>\n账户：%s\n%s' % (notify.e(u.email), notify.e(u.admin_ips or '已清空，这个账号现在无法登录')))
    elif act == 'reset_2fa':
        if u.role == 'admin' or not u.totp_enabled:
            return back(url, err='这个客户没有开启两步验证')
        if len((f.get('reason') or '').strip()) < 4:
            return back(url + '#twostep', err='请写明核实身份的方式，例如「工单 T123 里核对了最近两笔付款」')
        u.totp_enabled, u.totp_secret, u.recovery_codes = False, None, None
        db.query(Session).filter(Session.user_id == u.id).delete()
        mailer.send_totp(db, u, client_ip(request), on=False, by_support=True)
        audit(db, request, 'user_2fa_reset', u.email, (f.get('reason') or '')[:200])
        alarm(db, request, '<b>关闭客户的两步验证</b>\n客户：%s\n原因：%s' % (notify.e(u.email), notify.e((f.get('reason') or '')[:200])))
    elif act == 'adjust':
        amount = _cents(f.get('amount'), allow_negative=True)
        note = (f.get('note') or '').strip()
        if not amount:
            return back(url + '#wallet', err='请填写调整金额，例如 50 或 -12.5（美元，最多两位小数）')
        if not note:
            return back(url + '#wallet', err='请填写调整原因，客户会在余额明细里看到')
        lu = billing.lock(db, u.id)
        billing.post(db, lu, 'adjust', amount, actor=me, note=note)
        audit(db, request, 'balance_adjust', u.email, '%s %s' % (_usd(amount), note[:100]))
        alarm(db, request, '<b>调整余额 %s</b>\n客户：%s\n调整后余额：%s\n原因：%s' % (
            _usd(amount), notify.e(u.email), _usd(lu.balance), notify.e(note[:200])))
        db.commit()
        return back(url + '#wallet', ok='余额已调整为 %s' % _usd(lu.balance))
    elif act == 'credit':
        limit = _cents(f.get('credit_limit'))
        if limit is None or limit > billing.CREDIT_MAX:
            return back(url + '#wallet', err='欠费额度请填写 0 到 100000 之间的美元金额')
        lu = billing.lock(db, u.id)
        old = lu.credit_limit
        lu.credit_limit = limit
        audit(db, request, 'credit_limit', u.email, '%s → %s' % (_usd(old), _usd(limit)))
        alarm(db, request, '<b>修改欠费额度</b>\n客户：%s\n%s → %s' % (notify.e(u.email), _usd(old), _usd(limit)))
        db.commit()
        return back(url + '#wallet', ok='欠费额度已设为 %s' % _usd(limit))
    elif act == 'set_role':
        if u.role != 'admin' or f.get('admin_role') not in ROLES:
            return back(url, err='请选择角色')
        if u.id == me.id and f.get('admin_role') != 'owner':
            return back(url, err='不能降低自己的角色（防止后台没有超级管理员）')
        old = ROLES.get(role_of(u), '未分配')
        u.admin_role = f['admin_role']
        if u.id != me.id:
            db.query(Session).filter(Session.user_id == u.id, Session.kind == 'admin').delete()
        audit(db, request, 'admin_role', u.email, '%s → %s' % (old, ROLES[u.admin_role]))
        alarm(db, request, '<b>修改后台角色</b>\n账户：%s\n%s → %s' % (notify.e(u.email), old, ROLES[u.admin_role]))
    elif act == 'discount':
        try:
            rent_pct, ai_pct = int(f.get('rent_pct') or 0), int(f.get('ai_pct') or 0)
            until = (datetime.strptime(f['until'].strip(), '%Y-%m-%d').replace(tzinfo=CST) + timedelta(days=1)) if (f.get('until') or '').strip() else None
        except ValueError:
            return back(url + '#discount', err='折扣填 0–100 的整数；有效期格式为 年-月-日，例如 2027-06-30')
        if not (0 <= rent_pct <= 100 and 0 <= ai_pct <= 100):
            return back(url + '#discount', err='折扣填 0–100 的整数')
        if until and until <= now():
            return back(url + '#discount', err='有效期要晚于今天')
        old = '设备 %d%% · AI %d%%' % (u.rent_discount_pct or 0, u.ai_discount_pct or 0)
        u.rent_discount_pct, u.ai_discount_pct = rent_pct or None, ai_pct or None
        u.discount_until = until if (rent_pct or ai_pct) else None
        u.discount_note = (f.get('note') or '').strip()[:200] or None
        new = '设备 %d%% · AI %d%%%s' % (rent_pct, ai_pct, '，至 %s' % _dt(until - timedelta(seconds=1), '%Y-%m-%d') if until else '')
        audit(db, request, 'user_discount', u.email, '%s → %s' % (old, new))
        alarm(db, request, '<b>修改客户专属折扣</b>\n客户：%s\n%s → %s' % (notify.e(u.email), old, new))
        db.commit()
        return back(url + '#discount', ok='专属折扣已保存：%s' % new)
    elif act == 'give_machine':
        m = db.execute(select(Machine).where(Machine.id == int(f.get('machine_id') or 0)).with_for_update()).scalar_one_or_none()
        problem = fleet.not_deliverable(db, m) if m else '机器不存在'
        if problem:
            return back(url, err='这台机器现在不能分配：%s' % problem)
        charge = f.get('charge')
        months = int(f.get('months') or 1) if (f.get('months') or '').isdigit() else 1
        remark = (f.get('remark') or '').strip()[:200]
        if charge not in ('balance', 'paid', 'free') or months not in (1, 3, 6, 12):
            return back(url, err='请选择租期和收费方式')
        if charge in ('paid', 'free') and not remark:
            return back(url, err='线下收款请填转账凭证；不收费请写原因')
        try:
            o = fulfill.give_machine(db, u, m, months, charge, remark, me)
        except fulfill.GiveError as e:
            db.rollback()
            return back(url, err=str(e))
        audit(db, request, 'give_machine', o.no, '%s → %s，%d 个月，%s %s' % (m.label, u.email, months,
                                                                     {'balance': '余额扣款', 'paid': '线下已收款', 'free': '不收费'}[charge], remark))
        alarm(db, request, '<b>后台直接分配机器</b>\n客户：%s\n机器：%s\n%d 个月 · %s %s\n%s' % (
            notify.e(u.email), notify.e(m.label), months, {'balance': '余额扣款', 'paid': '线下已收款', 'free': '不收费'}[charge],
            _usd(o.total), notify.e(remark)))
        db.commit()
        mailer.kick()
        return back('/admin/orders/' + o.no, ok='已分配并开通，客户会收到开通邮件')
    elif act in ('api_suspend', 'api_restore'):
        if act == 'api_suspend' and u.api_access != 'approved':
            return back(url + '#api', err='这个用户的 API 权限当前不是开通状态')
        if act == 'api_restore' and u.api_access != 'suspended':
            return back(url + '#api', err='这个用户的 API 权限没有被停用')
        u.api_access = 'suspended' if act == 'api_suspend' else 'approved'
        audit(db, request, act, u.email)
    elif act == 'revoke_key':
        k = db.execute(select(ApiKey).where(ApiKey.id == int(f.get('key_id') or 0), ApiKey.user_id == u.id)).scalar_one_or_none()
        if not k or k.revoked_at:
            return back(url + '#api', err='密钥不存在或已吊销')
        k.revoked_at = now()
        audit(db, request, 'api_key_revoke', u.email, '%s %s…' % (k.name, k.prefix))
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
    others = []
    if o.status == 'preorder':
        ready = db.execute(select(Machine).where(fleet.deliverable(db)).order_by(Machine.model, Machine.chip, Machine.label)).scalars().all()
        free = [m for m in ready if m.spec_key == o.spec_key]
        others = [m for m in ready if m.spec_key != o.spec_key]
    log = db.execute(select(AuditLog).where(AuditLog.target == o.no).order_by(AuditLog.id.desc())).scalars().all()
    from ..models import Invoice
    from .. import console
    financial = role_of(me) in AREAS['money']
    receipt = db.execute(select(Invoice).where(Invoice.order_id == o.id)).scalar_one_or_none() if financial else None
    return render(request, 'order.html', nav='orders', o=o, free=free, others=others, log=log, refundable=billing.refundable(o),
                  receipt=receipt, approvals=pending_financial(db, [o.no]) if financial else {},
                  events=console.order_timeline(db, o, financial=financial, audit=role_of(me) == 'owner'))


def pending_financial(db, targets):
    q = (select(FinancialApproval).where(FinancialApproval.target.in_(targets), FinancialApproval.approved_at.is_(None))
         .order_by(FinancialApproval.created_at))
    grouped = {}
    for approval in db.scalars(q):
        grouped.setdefault(approval.target, []).append(approval)
    return grouped


def financial_review(db, request, me, target, action, details, reference_key=None):
    """Requires custody of the locked order or top-up before recording approval."""
    if action == 'mark_paid' and reference_key:
        payments.lock_receipt_reference(db, reference_key)
        method = reference_key.split(':', 1)[0]
        provider = method if method in ('alipay', 'usdt') else None
        if provider and db.scalar(select(PaymentReceipt.id).where(PaymentReceipt.provider == provider,
                                 PaymentReceipt.trade_no == details['remark'], PaymentReceipt.local_no != target).limit(1)):
            return '该外部交易号已属于另一笔付款'
    existing = pending_financial(db, [target]).get(target, [])
    candidate = next((item for item in existing if item.action == action), None)
    if candidate:
        if candidate.details != details:
            return '已有待复核申请，请核对并按申请中的数据提交'
        if candidate.submitted_by == me.id:
            return '此申请需要由另一位财务操作人复核'
        candidate.approved_by, candidate.approved_at = me.id, now()
        audit(db, request, 'financial_approved', target, '%s #%d' % (action, candidate.id))
        return None
    values = dict(target=target, action=action, details=details, reference_key=reference_key, created_at=now(), submitted_by=me.id)
    stmt = pg_insert(FinancialApproval).values(**values).on_conflict_do_nothing(index_elements=['reference_key'])
    approval_id = db.execute(stmt.returning(FinancialApproval.id)).scalar_one_or_none()
    if approval_id is None:
        return '该付款或退款凭证已有记录'
    if settings.dev_mode:
        candidate = db.get(FinancialApproval, approval_id)
        candidate.approved_by, candidate.approved_at = me.id, now()
        return None
    audit(db, request, 'financial_requested', target, '%s #%d' % (action, approval_id))
    db.commit()
    return '已提交申请，等待另一位财务操作人核对交易凭证'


def payment_reference(provider, action, value):
    value = value.strip()
    if re.fullmatch(r'[A-Za-z0-9_.:-]{4,128}', value):
        return '%s:%s:%s' % (provider, action, value)
    return None


@router.post('/orders/{no}')
async def order_action(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    o = db.execute(select(Order).where(Order.no == no).with_for_update()).scalar_one_or_none()
    if not o:
        return back('/admin/orders', err='订单不存在')
    url = '/admin/orders/' + no
    act = f.get('action')
    bad = deny(me, 'money' if act in ('mark_paid', 'refund', 'move_email') else 'assign' if act == 'assign' else 'support')
    if bad:
        return back(url, err=bad)
    if act in ('mark_paid', 'refund', 'move_email'):
        bad = step_up(request, f, me)
        if bad:
            return back(url, err=bad)
    if act == 'assign':
        m = db.execute(select(Machine).where(Machine.id == int(f.get('machine_id') or 0)).with_for_update()).scalar_one_or_none()
        if not m:
            return back(url, err='请选择一台空闲机器')
        if m.spec_key != o.spec_key and f.get('other_spec') != '1':
            return back(url, err='这台机器的配置和订单不同。如果要用它交付（例如免费升级），请勾选「确认用配置不同的机器交付」')
        problem = fleet.not_deliverable(db, m)
        if problem:
            return back(url, err='这台机器现在不能交付：%s' % problem)
        try:
            fulfill.manual_assign(db, o, m, me.id)
        except ValueError:
            return back(url, err='这个订单当前不能分配机器（只有等待开通的预定订单可以）')
        audit(db, request, 'manual_assign', o.no, '%s%s' % (m.label, '（配置不同：%s）' % m.spec_key if m.spec_key != o.spec_key else ''))
    elif act == 'mark_paid':
        if o.status not in ('unpaid', 'cancelled'):
            return back(url, err='只有待付款或已取消的订单可以手动确认收款')
        remark = (f.get('remark') or '').strip()[:128]
        if not remark:
            return back(url, err='请填写核对依据，例如支付宝或链上的交易号')
        reference_key = payment_reference(o.pay_method, 'receipt', remark)
        if not reference_key and not settings.dev_mode:
            return back(url, err='请填写独立的外部交易号')
        review = financial_review(db, request, me, o.no, 'mark_paid', {'remark': remark}, reference_key)
        if review:
            return back(url, err=review)
        o.status = 'unpaid'
        try:
            fulfill.on_paid(db, o, remark[:64] if reference_key else 'MANUAL-%d' % me.id, {'manual': me.email, 'remark': remark})
        except fulfill.FulfillmentError:
            db.rollback()
            return back(url, err='订单不满足交付条件，请核对付款并退款或重新处理')
        audit(db, request, 'mark_paid', o.no, f.get('remark'))
        alarm(db, request, '<b>手动确认收款 %s</b>\n订单：<code>%s</code>\n客户：%s\n依据：%s' % (
            _usd(o.total), notify.e(o.no), notify.e(o.user.email), notify.e((f.get('remark') or '')[:200])))
    elif act == 'cancel':
        if o.status != 'unpaid':
            return back(url, err='只有待付款的订单可以取消')
        o.status = 'cancelled'
        audit(db, request, 'cancel', o.no)
        if not o.guest:                 # nobody confirmed the address of an unpaid guest order: no email about it
            mailer.send_cancelled(db, o, by_admin=True)
    elif act == 'refund':
        left = billing.refundable(o)
        if o.status not in ('preorder', 'delivered') or left <= 0:
            return back(url, err='这个订单没有可以退的金额')
        amount = _cents(f.get('refund_amount')) if (f.get('refund_amount') or '').strip() else left
        if not amount or amount <= 0 or amount > left:
            return back(url, err='退款金额要大于 0，并且不能超过还没退的 %s' % _usd(left))
        to = 'balance' if o.pay_method == 'balance' else f.get('refund_to')
        if to not in ('balance', 'original'):
            return back(url, err='请选择退到哪里：客户的账户余额，或者原路退回（支付宝 / USDT）')
        ref = (f.get('refund_ref') or '').strip()[:120]
        if to == 'original' and not ref:
            return back(url, err='原路退回：请先在支付宝或钱包里完成退款，再把退款交易号填在这里')
        full = amount == left
        end = f.get('end_rental') == '1'
        reference_key = payment_reference(o.pay_method, 'refund', ref) if to == 'original' else None
        if to == 'original' and not reference_key and not settings.dev_mode:
            return back(url, err='请填写独立的外部退款交易号')
        review = financial_review(db, request, me, o.no, 'refund', {
            'amount': amount, 'to': to, 'ref': ref, 'end_rental': end, 'remark': (f.get('remark') or '').strip()[:200],
        }, reference_key)
        if review:
            return back(url, err=review)
        if to == 'balance':
            billing.refund_order(db, o, actor=me, note=f.get('remark') or ('订单 %s 退款' % o.no), amount=amount)
            ref = ref or '退回账户余额'
            audit(db, request, 'refund_balance', o.no, _usd(amount))
        o.refund_amount = (o.refund_amount or 0) + amount
        o.refund_ref = ('%s；%s' % (o.refund_ref, ref) if o.refund_ref else ref)[:120]
        if o.refund_amount >= o.total:
            o.status = 'refunded'
        d = db.get(Device, o.device_id, with_for_update=True) if o.device_id else None
        ended = ''
        if d and (end or o.status == 'refunded'):
            if o.kind == 'new':
                if d.status in ('active', 'pending', 'expired'):
                    fulfill.release_machine(d.machine, db=db, reason='refunded', actor_id=me.id)
                d.status = 'released'
                ended = '，租用已结束，机器已回收'
            elif o.kind == 'renew' and d.ends_at and not o.renewal_reversed:
                d.ends_at = fulfill.add_months(d.ends_at, -o.months)     # the refunded months come off the rental again
                d.reminded_days = None
                o.renewal_reversed = True
                ended = '，续费的 %d 个月已扣回' % o.months
        audit(db, request, 'refund', o.no, '%s %s %s%s' % (_usd(amount), ref, f.get('remark') or '', ended))
        alarm(db, request, '<b>订单%s退款 %s</b>\n订单：<code>%s</code>（%s）\n客户：%s\n退到：%s\n凭证：%s%s' % (
            '全额' if o.status == 'refunded' else '部分', _usd(amount), notify.e(o.no), '续费' if o.kind == 'renew' else '新租',
            notify.e(o.user.email), '账户余额' if to == 'balance' else '原路退回', notify.e(ref), notify.e(ended)))
        mailer.send_refunded(db, o, amount, to)
        from .. import webhooks
        webhooks.emit(db, o.user_id, 'order.refunded', dict(webhooks.order_data(o), refund={'amount': amount, 'to': to}))
        db.commit()
        mailer.kick()
        return back(url, ok='已退款 %s%s' % (_usd(amount), ended))
    elif act == 'move_email':
        from ..api.auth import clean_email
        from fastapi import HTTPException
        try:
            old, new = o.user.email, guest.move(db, o, clean_email(f.get('email')))
        except HTTPException:
            return back(url, err='邮箱格式不对')
        except guest.GuestError as e:
            return back(url, err=guest.MOVE_ERRORS.get(e.code, e.code))
        guest.notice_moved(o)
        audit(db, request, 'guest_moved', o.no, '%s → %s' % (old, new.email))
        db.commit()
        mailer.kick()
        return back(url, ok='已改成 %s%s' % (new.email, '，并给新邮箱发了付款成功的邮件' if o.status in ('preorder', 'delivered') else ''))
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
        item = func.json_array_elements(Device.ai).table_valued(column('value')).alias('ai_item')
        needs_setup = select(1).select_from(item).where(func.json_extract_path_text(item.c.value, 'status').is_distinct_from('active'))
        stmt = stmt.where(Device.status.in_(('active', 'pending')), needs_setup.exists())
    if q:
        like = '%' + q.strip() + '%'
        stmt = stmt.outerjoin(Machine, Device.machine_id == Machine.id).where(or_(User.email.ilike(like), Machine.label.ilike(like), Machine.ip.ilike(like)))
    order = Device.ends_at if status == 'active' else Device.id.desc()
    rows = db.execute(stmt.order_by(order).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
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
    swap = sorted(swap, key=lambda m: (not m.spare, m.id))          # spares first: they are there for this
    from .. import console
    from ..api.shop import live_of
    role = role_of(me)
    return render(request, 'device.html', nav='devices', d=d, swap=swap, renewals=renewals,
                  events=console.device_timeline(db, d, financial=role in AREAS['money'], audit=role == 'owner'), live=live_of(d))


@router.post('/devices/{did}')
async def device_action(did: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    d = db.execute(select(Device).where(Device.id == did).with_for_update()).scalar_one_or_none()
    if not d:
        return back('/admin/devices', err='记录不存在')
    url = '/admin/devices/%d' % did
    act = f.get('action')
    bad = deny(me, 'money' if act in ('ends_at', 'auto_renew') else 'fleet')     # a later end date is free rental time
    if bad:
        return back(url, err=bad)
    if act == 'auto_renew':
        d.auto_renew = f.get('on') == '1'
        d.auto_renew_tried = None
        audit(db, request, 'auto_renew_on' if d.auto_renew else 'auto_renew_off', 'device:%d' % d.id, '后台')
        db.commit()
        return back(url, ok='自动续费已%s' % ('开启' if d.auto_renew else '关闭'))
    if act in ('ai_on', 'ai_off'):
        prov = f.get('provider')
        items = [dict(a) for a in d.ai or []]
        newly = []
        for a in items:
            if a.get('provider') == prov:
                if act == 'ai_on' and a.get('status') != 'active':
                    newly.append(('%s %s' % (a.get('brand') or '', a.get('name') or '')).strip() or prov)
                a['status'] = 'active' if act == 'ai_on' else 'pending'
                a['changed_at'] = now().isoformat()
        d.ai = items
        audit(db, request, act, 'device:%d' % d.id, prov)
        if newly and d.status == 'active':
            mailer.send_ai_ready(db, d, newly)
    elif act == 'ends_at':
        try:
            local = datetime.strptime(f.get('ends_at', ''), '%Y-%m-%dT%H:%M').replace(tzinfo=CST)
        except ValueError:
            return back(url, err='日期格式不正确')
        old_end = d.ends_at
        d.ends_at = local
        d.reminded_days = None
        if d.status == 'expired' and local > now() and d.machine_id:
            d.status = 'active'
            fleet.unlock(db, d.machine, 'extended', me.id)
        audit(db, request, 'device_ends_at', 'device:%d' % d.id, local.isoformat())
        if d.status in ('active', 'expired') and old_end != local:
            mailer.send_ends_changed(db, d, old_end)
    elif act == 'swap':
        m = db.execute(select(Machine).where(Machine.id == int(f.get('machine_id') or 0)).with_for_update()).scalar_one_or_none()
        if not m or m.status != 'available' or d.status != 'active':
            return back(url, err='请选择一台空闲机器')
        old = d.machine
        fulfill.release_machine(old, 'maintenance', db=db, reason='swapped', actor_id=me.id)
        m.status = 'rented'
        d.machine_id = m.id
        d.machine = m
        audit(db, request, 'device_swap', 'device:%d' % d.id, '%s -> %s' % (old.label if old else '-', m.label))
        mailer.send_swapped(db, d)
    elif act == 'release':
        was = d.status
        if d.status != 'released':
            fulfill.release_machine(d.machine, db=db, reason='released', actor_id=me.id)
        d.status = 'released'
        audit(db, request, 'device_release', 'device:%d' % d.id)
        if was in ('active', 'expired'):
            mailer.send_released(db, d)
    else:
        return back(url, err='未知操作')
    db.commit()
    mailer.kick()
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
    return render(request, 'machines.html', nav='machines', rows=rows, status=status, q=q, renter=renter, off=fleet.offline_minutes(db),
                  online=fleet.online)


@router.get('/machines/new', response_class=HTMLResponse)
@router.get('/machines/{mid:int}', response_class=HTMLResponse)
def machine_form(request: Request, mid: int | None = None, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'fleet')
    m = db.get(Machine, mid) if mid else None
    if mid and not m:
        return back('/admin/machines', err='机器不存在')
    dev = db.execute(select(Device).where(Device.machine_id == m.id, Device.status.in_(('active', 'expired')))).scalar_one_or_none() if m else None
    ctx = {}
    if m:
        from .fleet_views import machine_context
        ctx = machine_context(db, m, request.query_params.get('range', '24h'))
    if not m:
        ctx.update(enrol(db, me, request))
        ctx['pairings'] = agent_pairing.pending(db) if role_of(me) == 'owner' else []
    return render(request, 'machine.html', nav='machines', m=m, dev=dev, specs=specs_for_select(),
                  copy=db.get(Machine, int(request.query_params.get('copy'))) if request.query_params.get('copy', '').isdigit() else None,
                  **ctx)


def enrol(db: DB, me: User, request: Request):
    """What the 添加机器 page shows about adding Macs with one command: the command while its key is valid, and the Macs
    that registered themselves in the last two days (so the person at the Mac sees it arrive)."""
    from ..models import MachineJob
    recent = db.execute(select(Machine).where(Machine.agent_token.is_not(None), Machine.created_at > now() - timedelta(hours=48))
                        .order_by(Machine.id.desc()).limit(12)).scalars().all()
    ips = [m.ip for m in recent if m.ip]
    shared = {ip for ip in ips if db.execute(select(func.count()).select_from(Machine).where(Machine.ip == ip)).scalar_one() > 1}
    last_job = {}
    for m in recent:
        j = db.execute(select(MachineJob).where(MachineJob.machine_id == m.id, MachineJob.kind == 'setup').order_by(MachineJob.id.desc()).limit(1)).scalar_one_or_none()
        if j:
            last_job[m.id] = j
    can_enrol = role_of(me) == 'owner'
    key = fleet.enroll_key(db) if can_enrol and (settings.dev_mode or verified(request)) else ''
    return {'enrol_cmd': key, 'enrol_until': fleet.enroll_key_until(db) if can_enrol else None,
            'can_enrol': can_enrol, 'dev_fleet': settings.dev_mode, 'enrol_hours': fleet.KEY_HOURS, 'enrolled': recent,
            'enrol_shared': shared, 'enrol_job': last_job, 'enrol_https': settings.site_url.startswith('https://'),
            'online': fleet.online, 'off': fleet.offline_minutes(db)}


@router.post('/machines/enrol')
async def machine_enrol_key(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    """Issue a registration key from the Add Machine page after an owner verifies the request."""
    require_area(me, 'owner')
    f = await form(request)
    url = '/admin/machines/new'
    bad = step_up(request, f, me)
    if bad:
        return back(url, err=bad)
    if f.get('action') == 'expire':
        store.put(db, 'agent_enroll_key_until', '')
        store.put(db, 'agent_enroll_serial', '')
        audit(db, request, 'fleet_key', None, '作废密钥')
        db.commit()
        return back(url, ok='安装命令已作废，已经登记的机器不受影响')
    hours = int(f.get('key_hours')) if (f.get('key_hours') or '').isdigit() and int(f.get('key_hours')) in fleet.KEY_HOURS else 24
    hours = hours if settings.dev_mode else 1
    try:
        fleet.new_enroll_key(db, hours, f.get('enroll_serial') or '')
    except ValueError:
        return back(url, err='请输入已核验的 Mac 序列号（6–32 位字母或数字）')
    audit(db, request, 'fleet_key', None, '新密钥，%d 小时有效' % hours)
    alarm(db, request, '<b>生成了新的 Mac 安装命令</b>（%d 小时有效）' % hours)
    db.commit()
    return back(url, ok='已生成安装命令，%d 小时内有效' % hours)


@router.post('/machines/pairings/{pairing_id:int}')
async def machine_pairing(pairing_id: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'owner')
    url = '/admin/machines/new'
    f = await form(request)
    bad = step_up(request, f, me)
    if bad:
        return back(url, err=bad)
    action = f.get('action')
    code = f.get('code') or ''
    try:
        if action == 'approve':
            machine = agent_pairing.approve(db, pairing_id, code)
            audit(db, request, 'fleet_pairing_approve', 'machine:%d' % machine.id, machine.label)
            message = '已确认设备，Mac 将自动完成登记'
        elif action == 'reject':
            agent_pairing.reject(db, pairing_id, code)
            audit(db, request, 'fleet_pairing_reject', 'pairing:%d' % pairing_id)
            message = '已拒绝登记请求'
        else:
            return back(url, err='无法识别的登记操作')
        db.commit()
    except ValueError as error:
        db.rollback()
        messages = {'already_registered': '此序列号已被其他机器占用，请检查库存',
                    'request_inactive': '该请求已处理或过期，请刷新列表',
                    'bad_code': '确认码与请求不一致，请刷新列表'}
        return back(url, err=messages.get(str(error), '无法处理登记请求，请核对设备后重试'))
    mailer.kick()
    return back(url, ok=message)


@router.post('/machines/{mid:int}/credentials', response_class=HTMLResponse)
async def machine_credentials(mid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'fleet')
    f = await form(request)
    reason = (f.get('reason') or '').strip()
    if not 4 <= len(reason) <= 200:
        raise HTTPException(400, '请填写工单编号和查看凭据的原因')
    machine = db.get(Machine, mid)
    if not machine:
        raise HTTPException(404, '机器不存在')
    bad = step_up(request, f, me)
    if bad:
        raise HTTPException(403, bad)
    audit(db, request, 'reveal_secrets', 'machine:%d' % mid, reason)
    db.commit()
    values = [unseal(getattr(machine, field)) for field in MACHINE_SECRETS]
    return render(request, 'machine_credentials.html', nav='machines', machine_id=mid, values=values)


@router.post('/machines/new')
@router.post('/machines/{mid:int}')
async def machine_save(request: Request, mid: int | None = None, db: DB = Depends(get_db), me: User = Depends(admin)):
    bad = deny(me, 'fleet')
    if bad:
        return back(request.url.path, err=bad)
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
    same = db.execute(select(Machine.id).where(Machine.label == f['label'], Machine.id != (m.id or 0))).first()
    if same:
        return back(request.url.path, err='已经有一台编号为「%s」的机器了，编号不能重复' % f['label'])
    if m.status == 'rented' and m.spec_key != f['spec']:
        return back(request.url.path, err='出租中的机器不能修改配置')
    m.model, m.chip = parts[0], parts[1]
    m.cpu, m.gpu, m.memory_gb, m.storage_gb = (int(x) for x in parts[2:])
    st = f.get('status')
    wiped = False
    if mid and m.dirty and st == 'available' and m.status != 'rented':
        # Back on sale after a customer: it must have been wiped, and every password the last customer saw must change.
        if not f.get('wiped'):
            return back(request.url.path, err='这台机器上一位客户用过：请先重装系统、清除数据，并勾选「已重装系统并更换了全部密码」')
        for k, name in (('ssh_password', 'SSH 密码'), ('uu_password', 'UU 远程连接密码'), ('sunlogin_code', '向日葵验证码')):
            old = unseal(getattr(m, k))
            if old and (not f.get(k) or f.get(k) == old):
                return back(request.url.path, err='请填写新的%s：不能留空，也不能和上一位客户用的一样' % name)
        if not f.get('ssh_password') and not unseal(m.ssh_password):
            return back(request.url.path, err='请填写新的 SSH 密码')
        wiped = True
    typed_ip = (f.get('ip') or '').strip() or None
    if typed_ip != m.ip:
        # An address typed here is kept as it is; emptying the field hands it back to the agent, which fills in the
        # public address the Mac reports from (not while a customer has the Mac: see fleet.learn_ip).
        m.ip_auto = typed_ip is None and bool(m.agent_token)
        if typed_ip is None and m.agent_token and m.status != 'rented':
            typed_ip = fleet.public_ip(m.agent_ip)
    for k in MACHINE_FIELDS:
        setattr(m, k, f.get(k) or None)
    m.ip = typed_ip
    serial = (f.get('serial') or '').strip().upper() or None
    if serial and not re.fullmatch(r'[A-Z0-9]{6,32}', serial):
        return back(request.url.path, err='序列号只能包含字母和数字（6–32 位）')
    if serial and db.execute(select(Machine.id).where(Machine.serial == serial, Machine.id != (mid or 0))).first():
        return back(request.url.path, err='另一台机器已经使用这个序列号')
    m.serial = serial
    from .fleet_views import parse_money
    try:
        m.cost_cny = parse_money(f.get('cost'))
        m.purchased_at = datetime.strptime(f['purchased_at'], '%Y-%m-%d').replace(tzinfo=CST) if f.get('purchased_at') else m.purchased_at
    except ValueError:
        return back(request.url.path, err='采购成本请填写金额（元），日期格式为 年-月-日')
    for k in MACHINE_SECRETS:
        if f.get(k):                       # an empty field keeps the stored secret
            setattr(m, k, seal(f[k]))
        if f.get('clear_' + k):
            setattr(m, k, None)
    if st in ('available', 'maintenance', 'recycle', 'setup') and m.status != 'rented':
        m.status = st
    if wiped:
        m.dirty = False
        audit(db, request, 'machine_wiped', 'machine:%d' % m.id, m.label)
    if not mid:
        db.add(m)
    db.flush()
    audit(db, request, 'machine_save', 'machine:%d' % m.id, '%s %s' % (m.label, m.status))
    served = fulfill.serve_preorders(db) if m.status == 'available' else 0
    db.commit()
    mailer.kick()
    msg = '已保存' + ('，并自动开通了 %d 个预定订单' % served if served else '')
    if m.status == 'available' and m.agent_token and m.access == 'locked':
        msg += '。注意：这台机器的远程仍是锁定状态，解锁或重新初始化之前不会交付给客户'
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
    bad = deny(me, 'money')
    if bad:
        return back(request.url.path, err=bad)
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


# ---------- API applications ----------

@router.get('/api', response_class=HTMLResponse)
def api_applications(request: Request, status: str = 'pending', db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(ApiApplication)
    if status in ('pending', 'approved', 'rejected'):
        stmt = stmt.where(ApiApplication.status == status)
    rows = db.execute(stmt.order_by(ApiApplication.id.desc()).limit(200)).scalars().all()
    users = db.execute(select(User).where(User.api_access.in_(('approved', 'suspended'))).order_by(User.id.desc())).scalars().all()
    key_count = dict(db.execute(select(ApiKey.user_id, func.count()).where(ApiKey.revoked_at.is_(None)).group_by(ApiKey.user_id)).all())
    return render(request, 'api.html', nav='api', rows=rows, status=status, users=users, key_count=key_count)


@router.post('/api/{aid}')
async def api_decide(aid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    bad = deny(me, 'money')
    if bad:
        return back(request.url.path, err=bad)
    f = await form(request)
    a = db.execute(select(ApiApplication).where(ApiApplication.id == aid).with_for_update()).scalar_one_or_none()
    if not a:
        return back('/admin/api', err='申请不存在')
    if a.status != 'pending':
        return back('/admin/api', err='这条申请已经处理过了')
    act = f.get('action')
    if act not in ('approve', 'reject'):
        return back('/admin/api', err='未知操作')
    note = (f.get('note') or '').strip()[:1000] or None
    if act == 'reject' and not note:
        return back('/admin/api', err='拒绝时请写明原因，客户会在邮件里看到')
    u = billing.lock(db, a.user_id)
    a.status = 'approved' if act == 'approve' else 'rejected'
    a.review_note, a.reviewer_id, a.reviewed_at = note, me.id, now()
    if u.api_access != 'suspended':
        u.api_access = a.status
    a.user = u
    mailer.send_api_decision(db, a, act == 'approve')
    audit(db, request, 'api_' + act, u.email, note)
    db.commit()
    mailer.kick()
    return back('/admin/api', ok='已%s，并已发邮件通知客户' % ('批准' if act == 'approve' else '拒绝'))


# ---------- balance: debts, top-ups, ledger ----------

@router.get('/billing', response_class=HTMLResponse)
def billing_page(request: Request, view: str = 'debt', page: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'money')
    grace = billing.grace_days(db)
    debtors = db.execute(select(User).where(User.balance < 0).order_by(User.debt_since)).scalars().all()
    credit_users = db.execute(select(User).where(User.credit_limit > 0).order_by(User.credit_limit.desc())).scalars().all()
    totals = {'debt': -sum(u.balance for u in debtors), 'overdue': sum(1 for u in debtors if billing.overdue(db, u)),
              'held': db.execute(select(func.coalesce(func.sum(User.balance), 0)).where(User.balance > 0)).scalar_one(),
              'credit': sum(u.credit_limit for u in credit_users)}
    if view == 'exceptions':
        stmt = select(PaymentReceipt).where(PaymentReceipt.state.in_(('pending', 'review')))
        total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
        rows = db.execute(stmt.order_by(PaymentReceipt.id.desc()).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    elif view == 'topups':
        stmt = select(TopUp)
        total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
        rows = db.execute(stmt.order_by(TopUp.id.desc()).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    elif view == 'ledger':
        stmt = select(BalanceTxn)
        total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
        rows = db.execute(stmt.order_by(BalanceTxn.id.desc()).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    else:
        view, rows, total = 'debt', debtors, len(debtors)
    return render(request, 'billing.html', nav='billing', view=view, rows=rows, total=total, page=page, pages=max(1, -(-total // PAGE)),
                  totals=totals, credit_users=credit_users, grace=grace, due=lambda u: billing.due_at(db, u),
                  is_overdue=lambda u: billing.overdue(db, u),
                  approvals=pending_financial(db, [row.no for row in rows]) if view == 'topups' else {})


@router.post('/topups/{no}')
async def topup_action(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    bad = deny(me, 'money')
    if bad:
        return back(request.url.path, err=bad)
    f = await form(request)
    t = db.execute(select(TopUp).where(TopUp.no == no).with_for_update()).scalar_one_or_none()
    if not t:
        return back('/admin/billing?view=topups', err='充值单不存在')
    if f.get('action') != 'mark_paid' or t.status == 'paid':
        return back('/admin/billing?view=topups', err='这笔充值不能手动确认')
    bad = step_up(request, f, me)
    if bad:
        return back('/admin/billing?view=topups', err=bad)
    remark = (f.get('remark') or '').strip()[:200]
    if not remark:
        return back('/admin/billing?view=topups', err='请填写核对依据，例如支付宝或链上的交易号')
    reference_key = payment_reference(t.pay_method, 'receipt', remark)
    if not reference_key and not settings.dev_mode:
        return back('/admin/billing?view=topups', err='请填写独立的外部交易号')
    review = financial_review(db, request, me, t.no, 'mark_paid', {'remark': remark}, reference_key)
    if review:
        return back('/admin/billing?view=topups', err=review)
    billing.credit_topup(db, t, remark[:64] if reference_key else 'MANUAL-%d' % me.id, {'manual': me.email, 'remark': remark})
    audit(db, request, 'topup_mark_paid', t.no, remark)
    alarm(db, request, '<b>手动确认充值 %s</b>\n充值单：<code>%s</code>\n客户：%s\n依据：%s' % (
        _usd(t.amount), notify.e(t.no), notify.e(t.user.email), notify.e(remark)))
    db.commit()
    mailer.kick()
    return back('/admin/billing?view=topups', ok='已确认到账，余额已增加 %s' % _usd(t.amount))


# ---------- Telegram notifications ----------

def _tg_events(f):
    return [k for k in notify.EVENTS if f.get('ev_' + k)]


def _chat_id(text):
    text = (text or '').strip()
    if text.startswith('@') and 5 <= len(text) <= 33 and text[1:].replace('_', '').isalnum():
        return text                                   # a public channel by username
    return text if text.lstrip('-').isdigit() and 3 <= len(text) <= 20 else None


@router.get('/notify', response_class=HTMLResponse)
def notify_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    return _notify_page(request, db)


def _notify_page(request, db, **extra):
    token = store.get(db, 'tg_token')
    recipients = db.execute(select(TgRecipient).order_by(TgRecipient.id)).scalars().all()
    log = db.execute(select(TgMessage).order_by(TgMessage.id.desc()).limit(40)).scalars().all()
    return render(request, 'notify.html', nav='notify', has_token=bool(token), token_tail=token[-4:] if token else '', recipients=recipients,
                  log=log, **extra)


@router.post('/notify')
async def notify_action(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    bad = deny(me, 'owner')
    if bad:
        return back(request.url.path, err=bad)
    f = await form(request)
    act = f.get('action')
    url = '/admin/notify'
    token = store.get(db, 'tg_token')
    if act == 'token':
        new = (f.get('tg_token') or '').strip()
        bad = step_up(request, f, me)
        if bad:
            return back(url, err=bad)
        if f.get('clear'):
            row = db.get(Setting, 'tg_token')
            if row:
                db.delete(row)
            audit(db, request, 'tg_settings', None, '清除机器人')
            mailer.notify_admin_security(db, '清除了 Telegram 机器人，所有 Telegram 通知已停止', me.email, client_ip(request))
            db.commit()
            return back(url, ok='已清除机器人 Token，Telegram 通知已停止')
        if not new:
            return back(url, err='请粘贴 BotFather 给你的机器人 Token')
        if ':' not in new or len(new) > 100:
            return back(url, err='Token 的格式不对，应该类似 123456789:AAE…')
        try:
            bot = notify.call(new, 'getMe')
        except notify.TgError as ex:
            return back(url, err='无法用这个 Token 连接机器人：%s' % ex)
        store.put(db, 'tg_token', new)
        audit(db, request, 'tg_settings', None, '机器人 @%s' % bot.get('username'))
        alarm(db, request, '<b>更换了 Telegram 机器人</b>\n新机器人：@%s' % notify.e(str(bot.get('username'))))
        db.commit()
        return back(url, ok='已连接机器人 @%s' % bot.get('username'))
    if act == 'discover':
        if not token:
            return back(url, err='请先设置机器人 Token')
        try:
            chats = notify.discover(token)
        except notify.TgError as ex:
            return back(url, err='查找失败：%s' % ex)
        return _notify_page(request, db, chats=chats, discovered=True)
    if act in ('add', 'edit'):
        chat = _chat_id(f.get('chat_id'))
        label = (f.get('label') or '').strip()[:80]
        events = _tg_events(f)
        if not chat:
            return back(url, err='Chat ID 应该是一串数字（群和频道以 -100 开头），或者公开频道的 @用户名')
        if not label:
            return back(url, err='请给这个接收人起个名字，例如「运营群」')
        if not events:
            return back(url, err='请至少勾选一种通知')
        if act == 'add':
            r = TgRecipient(chat_id=chat, label=label, events=events, enabled=True)
            db.add(r)
        else:
            r = db.get(TgRecipient, int(f.get('rid') or 0))
            if not r:
                return back(url, err='接收人不存在')
            r.chat_id, r.label, r.events, r.enabled = chat, label, events, bool(f.get('enabled'))
        audit(db, request, 'tg_recipient', label, '%s %s' % (chat, ','.join(events)))
        db.commit()
        return back(url, ok='已保存接收人「%s」' % label)
    if act in ('delete', 'test'):
        r = db.get(TgRecipient, int(f.get('rid') or 0))
        if not r:
            return back(url, err='接收人不存在')
        if act == 'delete':
            db.delete(r)
            audit(db, request, 'tg_recipient', r.label, '删除')
            db.commit()
            return back(url, ok='已删除')
        if not token:
            return back(url, err='请先设置机器人 Token')
        try:
            notify.send_now(token, r.chat_id, '✅ <b>macyun 测试消息</b>\n这个%s会收到：%s' % (
                notify.e(r.label), '、'.join(notify.EVENTS[k].split('（')[0] for k in r.events if k in notify.EVENTS)))
        except notify.TgError as ex:
            return back(url, err='发送失败：%s。如果是群，请先把机器人拉进群；如果是个人，请先给机器人发一条消息。' % ex)
        return back(url, ok='测试消息已发送到「%s」' % r.label)
    if act == 'retry':
        m = db.get(TgMessage, int(f.get('mid') or 0))
        if m and m.status == 'failed':
            m.status, m.attempts, m.sent_at = 'queued', 0, None
            db.commit()
            mailer.kick()
        return back(url, ok='已重新排队')
    return back(url, err='未知操作')


# ---------- settings, mail, audit ----------

@router.get('/settings', response_class=HTMLResponse)
def settings_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    require_area(me, 'owner')
    vals = {k: store.get(db, k) for k in store.DEFAULTS if k not in store.SECRET}
    return render(request, 'settings.html', nav='settings', v=vals, has_key=bool(store.get(db, 'epay_key')),
                  has_usdt_key=bool(store.get(db, 'epusdt_key')), notify=settings.site_url + '/api/pay/notify',
                  usdt_notify=settings.site_url + '/api/pay/usdt/notify', dev=settings.dev_mode, smtp=bool(settings.smtp_host),
                  admin_email=settings.admin_email, epay_ready=store.epay_ready(db), epusdt_ready=store.epusdt_ready(db))


@router.post('/settings')
async def settings_save(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    bad = deny(me, 'owner')
    if bad:
        return back(request.url.path, err=bad)
    f = await form(request)
    bad = step_up(request, f, me)
    if bad:
        return back('/admin/settings', err=bad)
    before = {k: store.get(db, k) for k in ('rate', 'epay_gateway', 'epay_pid', 'epay_key', 'epusdt_base', 'epusdt_pid',
                                           'epusdt_key', 'pay_alipay', 'pay_usdt', 'credit_grace_days')}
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
    base = (f.get('epusdt_base') or '').rstrip('/')
    if base and not base.startswith('https://') and not settings.dev_mode:
        return back('/admin/settings', err='epusdt 地址需要以 https:// 开头')
    token, network = (f.get('epusdt_token') or '').lower(), (f.get('epusdt_network') or '').lower()
    if bool(token) != bool(network) or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in token + network):
        return back('/admin/settings', err='币种和网络要么都填（例如 usdt 和 tron），要么都留空让客户在收银台自己选')
    try:
        grace = int(f.get('credit_grace_days') or '7')
        assert 0 <= grace <= 365
    except (ValueError, AssertionError):
        return back('/admin/settings', err='欠费补款期限请填写 0 到 365 之间的天数')
    store.put(db, 'epusdt_base', base)
    store.put(db, 'epusdt_pid', f.get('epusdt_pid'))
    store.put(db, 'epusdt_key', f.get('epusdt_key'))
    store.put(db, 'epusdt_token', token)
    store.put(db, 'epusdt_network', network)
    store.put(db, 'pay_alipay', '1' if f.get('pay_alipay') else '0')
    store.put(db, 'pay_usdt', '1' if f.get('pay_usdt') else '0')
    store.put(db, 'credit_grace_days', str(grace))
    store.put(db, 'api_open', '1' if f.get('api_open') else '0')
    store.put(db, 'site_name', f.get('site_name') or 'macyun')
    audit(db, request, 'settings', None, 'rate=%s gateway=%s pid=%s usdt=%s pid=%s grace=%d' % (r, gw, f.get('epay_pid'), base,
                                                                                         f.get('epusdt_pid'), grace))
    changed = [k for k, v in before.items() if store.get(db, k) != v]
    if changed:
        names = {'rate': '汇率', 'epay_gateway': '易支付地址', 'epay_pid': '易支付商户号', 'epay_key': '易支付密钥',
                 'epusdt_base': 'epusdt 地址', 'epusdt_pid': 'epusdt 商户号', 'epusdt_key': 'epusdt 密钥', 'pay_alipay': '支付宝开关',
                 'pay_usdt': 'USDT 开关', 'credit_grace_days': '欠费补款期限'}
        alarm(db, request, '<b>修改了收款设置</b>\n改动：%s' % '、'.join(names[k] for k in changed))
    db.commit()
    return back('/admin/settings', ok='设置已保存')


@router.get('/audit', response_class=HTMLResponse)
def audit_log(request: Request, q: str = '', action: str = '', page: int = 1, export: str = '', db: DB = Depends(get_db),
              me: User = Depends(admin)):
    require_area(me, 'owner')
    if export == 'csv' and me.totp_enabled and not verified(request):
        raise HTTPException(403, '导出前请验证账户安全')
    stmt = select(AuditLog).outerjoin(User, AuditLog.actor_id == User.id)
    if action in ACTIONS:
        stmt = stmt.where(AuditLog.action == action)
    if q.strip():
        like = '%' + q.strip()[:100] + '%'
        stmt = stmt.where(or_(AuditLog.target.ilike(like), AuditLog.detail.ilike(like), User.email.ilike(like)))
    if export == 'csv':
        import csv
        import io
        rows = db.execute(stmt.order_by(AuditLog.id.desc()).limit(50000)).scalars().all()
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(['time', 'actor', 'action', 'target', 'detail'])
        for l in rows:
            # a leading = + - @ would be run as a formula by spreadsheet apps
            cells = [_dt(l.created_at, '%Y-%m-%d %H:%M:%S'), l.actor.email if l.actor else 'system', l.action, l.target or '', l.detail or '']
            w.writerow(["'" + c if c[:1] in ('=', '+', '-', '@') else c for c in cells])
        audit(db, request, 'audit_export', None, 'q=%s action=%s rows=%d' % (q[:60], action, len(rows)))
        db.commit()
        from fastapi.responses import Response
        return Response('\ufeff' + buf.getvalue(), media_type='text/csv; charset=utf-8',
                        headers={'Content-Disposition': 'attachment; filename="macyun-audit.csv"'})
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = db.execute(stmt.order_by(AuditLog.id.desc()).offset((max(page, 1) - 1) * PAGE).limit(PAGE)).scalars().all()
    return render(request, 'audit.html', nav='audit', rows=rows, q=q, action=action, page=page, total=total,
                  pages=max(1, -(-total // PAGE)))
