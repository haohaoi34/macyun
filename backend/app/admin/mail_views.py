"""The email pages of the back office: what was sent (with stats, filters and the message as the customer saw it), the
gallery of every customer email in every language with test sends, and the addresses we no longer write to."""
import math
from datetime import timedelta
from html import escape

from fastapi import Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DB

from .. import mail_samples, mailer, ratelimit
from ..db import get_db
from ..mail_texts import T
from ..models import MailSuppression, OutMail, User, now
from .views import admin, audit, back, deny, form, render, router

KIND = {'code': '验证码', 'welcome': '注册欢迎', 'exists': '重复注册提醒', 'unpaid': '待付款提醒', 'cancelled': '订单取消',
        'delivered': '开通通知', 'preorder': '预定通知', 'renewed': '续费通知', 'late': '预定超时', 'ai_ready': 'AI 已开通',
        'swapped': '换机通知', 'ends_changed': '到期时间调整', 'expiring': '到期提醒', 'expired': '已到期', 'wipe_soon': '清除前提醒',
        'released': '租用结束', 'autorenew': '自动续费', 'compensated': '故障补偿', 'reset': '重置完成', 'topup': '充值到账',
        'refund': '退款', 'overdue': '欠费提醒', 'ticket_open': '工单已收到', 'ticket': '工单回复', 'hosting': '托管申请',
        'api_approved': 'API 通过', 'api_rejected': 'API 未通过', 'signin': '登录提醒', 'pwchange': '密码修改', 'totp': '两步验证',
        'key': 'API 密钥', 'card_preorder': '点卡预定', 'card_delivered': '点卡发货', 'card_replaced': '点卡换卡',
        'card_refund': '点卡退款', 'admin': '后台提醒', 'test': '测试邮件'}
STATUS = {'sent': ('已发送', 'green'), 'queued': ('排队中', 'orange'), 'failed': ('失败', 'red'), 'suppressed': ('未发送', 'gray')}
LANG_NAMES = {'zh-CN': '简体中文', 'zh-TW': '繁體中文', 'en': 'English', 'ja': '日本語', 'ko': '한국어', 'es': 'Español', 'pt': 'Português',
              'fr': 'Français', 'de': 'Deutsch', 'ru': 'Русский'}
PER_PAGE = 50
# the stored message shown inside the back office: no script, no outside requests, links open in a new tab
PREVIEW_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; sandbox allow-popups allow-popups-to-escape-sandbox"


def _preview(html):
    html = html.replace('<head>', '<head>\n<base target="_blank">', 1)
    return HTMLResponse(html, headers={'Content-Security-Policy': PREVIEW_CSP, 'X-Frame-Options': 'SAMEORIGIN', 'Cache-Control': 'no-store'})


def _stats(db):
    t = now()
    day = dict(db.execute(select(OutMail.status, func.count()).where(OutMail.created_at >= t - timedelta(days=1)).group_by(OutMail.status)).all())
    week = dict(db.execute(select(OutMail.status, func.count()).where(OutMail.created_at >= t - timedelta(days=7), OutMail.status.in_(('sent', 'failed')))
                           .group_by(OutMail.status)).all())
    done = week.get('sent', 0) + week.get('failed', 0)
    waiting = db.execute(select(func.count()).select_from(OutMail).where(OutMail.status == 'queued')).scalar()
    retrying = db.execute(select(func.count()).select_from(OutMail).where(OutMail.status == 'queued', OutMail.next_try_at.is_not(None))).scalar()
    return {'sent': day.get('sent', 0), 'failed': day.get('failed', 0), 'suppressed': day.get('suppressed', 0), 'queued': waiting,
            'retrying': retrying, 'rate': round(100 * week.get('failed', 0) / done, 1) if done else None,
            'blocked': db.execute(select(func.count()).select_from(MailSuppression)).scalar()}


@router.get('/mail', response_class=HTMLResponse)
def mail(request: Request, status: str = '', kind: str = '', q: str = '', page: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(OutMail)
    if status in STATUS:
        stmt = stmt.where(OutMail.status == status)
    if kind in KIND:
        stmt = stmt.where(OutMail.kind == kind)
    if q.strip():
        like = '%' + q.strip().lower() + '%'
        stmt = stmt.where(or_(func.lower(OutMail.to).like(like),
                              (OutMail.kind != 'code') & func.lower(OutMail.subject).like(like)))
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar()
    pages = max(1, math.ceil(total / PER_PAGE))
    page = min(max(1, page), pages)
    rows = db.execute(stmt.order_by(OutMail.created_at.desc(), OutMail.id.desc()).offset((page - 1) * PER_PAGE).limit(PER_PAGE)).scalars().all()
    blocked = {e for (e,) in db.execute(select(MailSuppression.email).where(MailSuppression.email.in_({r.to.lower() for r in rows}))).all()} if rows else set()
    return render(request, 'mail.html', nav='mail', tab='log', rows=rows, total=total, page=page, pages=pages, status=status, kind=kind, q=q,
                  KIND=KIND, STATUS=STATUS, stats=_stats(db), blocked=blocked)


@router.get('/mail/blocked', response_class=HTMLResponse)
def mail_blocked(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    rows = db.execute(select(MailSuppression).order_by(MailSuppression.created_at.desc()).limit(500)).scalars().all()
    return render(request, 'mail_blocked.html', nav='mail', tab='blocked', rows=rows, stats=_stats(db))


@router.post('/mail/blocked')
async def mail_blocked_change(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    bad = deny(me, 'support')
    if bad:
        return back('/admin/mail/blocked', err=bad)
    email = (f.get('email') or '').strip().lower()
    if f.get('action') == 'add':
        if '@' not in email or len(email) > 254:
            return back('/admin/mail/blocked', err='请填写正确的邮箱地址')
        mailer.suppress(db, email, f.get('reason') or '后台手动添加', source='manual')
        audit(db, request, 'mail_suppress', email, f.get('reason') or None)
        db.commit()
        return back('/admin/mail/blocked', ok='以后不会再给 %s 发邮件（验证码和后台提醒除外）' % email)
    row = db.get(MailSuppression, email)
    if row is None:
        return back('/admin/mail/blocked', err='这个地址不在列表里')
    db.delete(row)
    audit(db, request, 'mail_unsuppress', email)
    db.commit()
    return back('/admin/mail/blocked', ok='已恢复给 %s 发邮件' % email)


@router.get('/mail/templates', response_class=HTMLResponse)
def mail_templates(request: Request, id: str = 'delivered', lang: str = 'zh-CN', me: User = Depends(admin)):
    if id not in mail_samples.BY_ID:
        id = 'delivered'
    if lang not in T:
        lang = 'zh-CN'
    subject, text, _ = mail_samples.render(lang, id, to=me.email, user_id=me.id)
    groups = [(name, mail_samples.CATALOG[a:b]) for name, a, b in mail_samples.GROUPS]
    return render(request, 'mail_templates.html', nav='mail', tab='templates', groups=groups, sid=id, lang=lang, LANG_NAMES=LANG_NAMES,
                  subject=subject, text=text, entry=mail_samples.BY_ID[id], KIND=KIND)


@router.get('/mail/templates/{sid}/html', response_class=HTMLResponse)
def mail_template_html(sid: str, lang: str = 'zh-CN', me: User = Depends(admin)):
    if sid not in mail_samples.BY_ID or lang not in T:
        return PlainTextResponse('not found', status_code=404)
    return _preview(mail_samples.render(lang, sid, to=me.email, user_id=me.id)[2])


@router.post('/mail/templates/{sid}/test')
async def mail_template_test(sid: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    lang = f.get('lang') if f.get('lang') in T else 'zh-CN'
    url = '/admin/mail/templates?id=%s&lang=%s' % (sid, lang)
    if sid not in mail_samples.BY_ID:
        return back('/admin/mail/templates', err='没有这个模板')
    try:
        ratelimit.hit('mailtest:admin:%d' % me.id, 30, 3600)
    except HTTPException:
        return back(url, err='测试邮件发得太频繁了，一小时后再试')
    subject, text, html = mail_samples.render(lang, sid, to=me.email, user_id=me.id)
    db.add(OutMail(to=me.email, subject=('[测试] ' + subject)[:255], body=text, html=html, kind='test', user_id=me.id))
    audit(db, request, 'mail_test', sid, '%s → %s' % (lang, me.email))
    db.commit()
    mailer.kick()
    return back(url, ok='测试邮件已排队，发到 %s。几秒后在「发送记录」里能看到结果。' % me.email)


@router.get('/mail/{mid:int}', response_class=HTMLResponse)
def mail_one(mid: int, request: Request, w: int = 0, db: DB = Depends(get_db), me: User = Depends(admin)):
    m = db.get(OutMail, mid)
    if m is None:
        return back('/admin/mail', err='没有这封邮件')
    if m.kind == 'code':
        return back('/admin/mail', err='验证码邮件内容已隐藏')
    return render(request, 'mail_one.html', nav='mail', tab='log', m=m, KIND=KIND, STATUS=STATUS, w=390 if w == 390 else 0,
                  blocked=mailer.suppressed(db, m.to))


@router.get('/mail/{mid:int}/html', response_class=HTMLResponse)
def mail_one_html(mid: int, db: DB = Depends(get_db), me: User = Depends(admin)):
    m = db.get(OutMail, mid)
    if m is None or m.kind == 'code' or not m.html:
        return _preview('<!DOCTYPE html><html><head><meta charset="utf-8"></head><body style="font:14px -apple-system,sans-serif;color:#6e6e73;padding:24px">'
                        '%s</body></html>' % escape('这封邮件没有 HTML 版本（较早的邮件或验证码邮件，内容已清除）。'))
    return _preview(m.html)


@router.post('/mail/{mid:int}/retry')
async def mail_retry(mid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    await form(request)
    m = db.get(OutMail, mid)
    if m is None or m.status not in ('failed', 'suppressed'):
        return back('/admin/mail', err='只有失败或未发送的邮件可以重发')
    if mailer.suppressed(db, m.to) and m.kind not in ('code', 'admin'):
        return back('/admin/mail/%d' % mid, err='这个地址在「停止发送」列表里，先把它移出列表再重发')
    m.status, m.attempts, m.next_try_at, m.error = 'queued', 0, None, None
    audit(db, request, 'mail_retry', str(m.id), m.to)
    db.commit()
    mailer.kick()
    return back('/admin/mail/%d' % mid, ok='已重新排队')
