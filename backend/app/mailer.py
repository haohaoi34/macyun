"""Emails. Messages are written to the out_mail table inside the current transaction and sent by the background
worker (tasks.py) after commit. Customer emails use the order's language; admin alerts are in Chinese."""
import logging
import re
import smtplib
import ssl
import threading
from datetime import timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from sqlalchemy import select
from sqlalchemy.orm import object_session

from .config import settings
from .mail_template import BRAND, SIGNATURE, render
from .mail_texts import CNY, MONTHS, SIZE, T, USD, ZONE
from .models import OutMail, now

log = logging.getLogger('macyun.mail')
LANGS = list(T)
_wake = threading.Event()


def lang_of(code):
    code = (code or '').strip()
    for l in LANGS:
        if l.lower() == code.lower():
            return l
    return 'zh-TW' if code.lower() in ('zh-hant', 'zh-hk') else 'zh-CN' if code.lower().startswith('zh') else 'en'


def site_dir(lang):
    return lang.lower()


def link(lang, path):
    return '%s/%s/%s' % (settings.site_url, site_dir(lang), path)


# ---------- formatting, the same conventions as the website ----------

def _group(digits, sep):
    out = []
    while len(digits) > 3:
        out.insert(0, digits[-3:])
        digits = digits[:-3]
    out.insert(0, digits)
    return sep.join(out)


def _num(minor, sep, dec):
    whole, frac = divmod(int(minor), 100)
    s = _group(str(whole), sep)
    return s + (dec + '%02d' % frac if frac else '')


def usd(lang, cents):
    pat, sep, dec = USD[lang]
    return pat.replace('{n}', _num(cents, sep, dec))


def cny(lang, fen):
    _, sep, dec = USD[lang]
    whole, frac = divmod(int(fen), 100)
    return CNY[lang].replace('{n}', _group(str(whole), sep) + dec + '%02d' % frac)


def size(lang, gb):
    gbf, tbf = SIZE[lang]
    return tbf.replace('{n}', str(gb // 1024)) if gb >= 1024 and gb % 1024 == 0 else gbf.replace('{n}', str(gb))


def spec(lang, model, chip, memory_gb, storage_gb):
    return '%s %s · %s · %s' % (model, chip, size(lang, memory_gb), size(lang, storage_gb))


def _local(lang, dt):
    hours, label = ZONE[lang]
    return dt.astimezone(timezone(timedelta(hours=hours))), label


def date(lang, dt):
    d, _ = _local(lang, dt)
    if lang in ('zh-CN', 'zh-TW', 'ja'):
        return '%d年%d月%d日' % (d.year, d.month, d.day)
    if lang == 'ko':
        return '%d년 %d월 %d일' % (d.year, d.month, d.day)
    m = MONTHS[lang][d.month - 1]
    if lang == 'en':
        return '%s %d, %d' % (m, d.day, d.year)
    if lang in ('es', 'pt'):
        return '%d de %s de %d' % (d.day, m, d.year)
    if lang == 'de':
        return '%d. %s %d' % (d.day, m, d.year)
    if lang == 'ru':
        return '%d %s %d г.' % (d.day, m, d.year)
    return '%d %s %d' % (d.day, m, d.year)        # fr


def datetime_(lang, dt):
    d, label = _local(lang, dt)
    hm = '%02d:%02d' % (d.hour, d.minute)
    day = date(lang, dt)
    if lang in ('zh-CN', 'zh-TW', 'ja'):
        return '%s %s（%s）' % (day, hm, label)
    if lang == 'ko':
        return '%s %s(%s)' % (day, hm, label)
    if lang == 'en':
        h12 = d.hour % 12 or 12
        return '%s at %d:%02d %s (%s)' % (day, h12, d.minute, 'AM' if d.hour < 12 else 'PM', label)
    joiner = {'es': 'a las', 'pt': 'às', 'fr': 'à', 'de': 'um', 'ru': 'в'}[lang]
    hm = '%d h %02d' % (d.hour, d.minute) if lang == 'fr' else hm
    tail = ' Uhr' if lang == 'de' else ''
    return '%s %s %s%s (%s)' % (day, joiner, hm, tail, label)


# ---------- queueing ----------

def queue(db, to, subject, body, kind):
    if not to:
        return
    db.add(OutMail(to=to, subject=subject[:255], body=body, kind=kind))


def _compose(lang, key_body, **kw):
    t = T[lang]
    kw.setdefault('support', link(lang, 'support/'))
    body = t[key_body].replace('macyun', BRAND).format(**kw)
    return '%s\n\n%s%s%s\n%s' % (t['hello'].replace('macyun', BRAND), body, SIGNATURE, BRAND, t['footer'].format(**kw))


def send_code(db, email, lang, purpose, code, minutes=10):
    lang = lang_of(lang)
    t = T[lang]
    queue(db, email, t['code_subject_' + purpose].format(code=code), _compose(lang, 'code_body', code=code, minutes=minutes), 'code')


def _order_mail(order, kind):
    db = object_session(order)
    user = order.user
    lang = lang_of(order.lang)
    t = T[lang]
    sp = spec(lang, order.model, order.chip, order.memory_gb, order.storage_gb)
    kw = {'no': order.no, 'spec': sp, 'link': link(lang, 'account/') if kind != 'preorder' else link(lang, 'orders/?no=' + order.no),
          'hours': settings.preorder_hours, 'ai': t['ai_note'] if order.ai else ''}
    dev = order.device
    if dev and dev.ends_at:
        kw['until'] = date(lang, dev.ends_at)
    if order.deadline_at:
        kw['deadline'] = datetime_(lang, order.deadline_at)
    body = _compose(lang, kind + '_body', **kw)
    if order.pay_method == 'balance':
        paid = t['paid_balance'].format(amount=usd(lang, order.total))
    else:
        paid = t['paid_line'].format(amount='%s (%s)' % (cny(lang, order.total_cny), usd(lang, order.total)))
    body = body.replace('\n\n—\n', '\n\n%s\n\n—\n' % paid, 1)
    queue(db, user.email, t[kind + '_subject'].format(**kw), body, kind)


def send_delivered(order):
    _order_mail(order, 'delivered')


def send_preorder(order):
    _order_mail(order, 'preorder')


def send_renewed(order):
    _order_mail(order, 'renewed')


def _admin(db, subject, body):
    if settings.admin_email:
        queue(db, settings.admin_email, '[macyun 后台] ' + subject, body + '\n\n后台：%s/admin/' % settings.site_url, 'admin')


def _cn_spec(o):
    return spec('zh-CN', o.model, o.chip, o.memory_gb, o.storage_gb)


def notify_admin_paid(order):
    db = object_session(order)
    ai = '、'.join('%s %s%s' % (a['brand'], a['name'], '（含包赔）' if a['guard'] else '') for a in order.ai) or '无'
    state = '已自动开通' if order.status == 'delivered' else '无现货，已转预定，需在 %s 前开通' % datetime_('zh-CN', order.deadline_at)
    _admin(db, '新订单 %s · %s' % (order.no, '已自动开通' if order.status == 'delivered' else '预定，待开通'),
           '订单 %s 已付款 %s。\n配置：%s，%d 个月\nAI 订阅：%s\n客户：%s，联系方式：%s\n状态：%s' % (
               order.no, ('%s，从账户余额扣款%s' % (usd('zh-CN', order.total), '（API 下单）' if order.api_key_id else '')) if order.pay_method == 'balance'
               else '%s（%s）' % (cny('zh-CN', order.total_cny), usd('zh-CN', order.total)),
               _cn_spec(order), order.months, ai, order.user.email, order.contact or '—', state) +
           ('\n\n请在机器上开通 AI 订阅，然后在后台订单页标记为已开通。' if order.ai else ''))


def notify_admin_fleet(db, subject, body):
    """Machine alerts from the fleet agent (offline, Activation Lock, failed lock/unlock)."""
    _admin(db, subject, body)


def notify_admin_deadline(order):
    db = object_session(order)
    _admin(db, '预定即将超时 %s' % order.no,
           '预定订单 %s（%s）需在 %s 前开通，目前还没有分配机器。\n请尽快在「机器库存」添加一台相同配置的机器，系统会自动分配。' % (
               order.no, _cn_spec(order), datetime_('zh-CN', order.deadline_at)))


def notify_admin_login(db, user, ip, agent):
    _admin(db, '后台登录提醒：%s' % user.email,
           '%s 于 %s 登录了后台。\nIP：%s\n浏览器：%s\n\n如果不是你本人，请立即修改这个账户的密码，并在「账户安全」里退出其他设备。' % (
               user.email, datetime_('zh-CN', now()), ip, (agent or '')[:160]))


# ---------- security notices and reminders for customers ----------

def _customer_mail(db, user, lang, subject_key, body_key, kind, **kw):
    lang = lang_of(lang)
    kw.setdefault('login', link(lang, 'login/'))
    queue(db, user if isinstance(user, str) else user.email, T[lang][subject_key].format(**kw), _compose(lang, body_key, **kw), kind)


def send_account_exists(db, email, lang):
    """Someone asked for a sign-up code for an address that already has an account. The answer on the website is the
    same as for a new address, so nobody can find out which addresses are registered."""
    _customer_mail(db, email, lang, 'exists_subject', 'exists_body', 'exists')


# E-mails a customer can switch off on the account page (Account & security). Everything else (codes, password and
# two-step changes, payments, failures, the notice that a rental has ended) is always sent.
OPTIONAL = ('expiry', 'signin', 'service')


def wants(user, key):
    """expiry: reminders before a rental ends · signin: sign-in from a new network · service: renewals that went through
    and outage compensation."""
    return bool((getattr(user, 'notify', None) or {}).get(key, True))


def send_totp(db, user, ip, on, by_support=False):
    """Two-step sign-in was switched on or off for a customer (by them, or by our staff at their request)."""
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'totp_on_subject' if on else 'totp_off_subject',
                   'totp_reset_body' if by_support else 'totp_on_body' if on else 'totp_off_body', 'totp',
                   time=datetime_(lang, now()), ip=ip or '?')


def send_signin(db, user, ip, agent):
    if not wants(user, 'signin'):
        return
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'signin_subject', 'signin_body', 'signin', time=datetime_(lang, now()), ip=ip or '?',
                   agent=(agent or '?')[:160])


def send_password_changed(db, user, ip, reset=False):
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'pwchange_subject', 'pwreset_body' if reset else 'pwchange_body', 'pwchange',
                   time=datetime_(lang, now()), ip=ip or '?')


def send_key_created(db, user, key, ip):
    lang = lang_of(user.lang)
    t = T[lang]
    _customer_mail(db, user, lang, 'key_subject', 'key_body', 'key', time=datetime_(lang, now()), ip=ip or '?', name=key.name,
                   scope=t['scope_trade'] if key.scope == 'trade' else t['scope_read'],
                   ips=(key.allowed_ips or '').replace(',', ', ') or t['ips_any'], link=link(lang, 'account/?tab=api'))


def send_topup_paid(db, topup, user):
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'topup_subject', 'topup_body', 'topup', amount=usd(lang, topup.amount), no=topup.no,
                   balance=usd(lang, user.balance) if user.balance >= 0 else '−' + usd(lang, -user.balance),
                   link=link(lang, 'account/?tab=balance'))


def send_refunded(db, order, amount, to):
    """A refund an admin made: to the account balance or back through the payment gateway."""
    user = order.user
    lang = lang_of(user.lang)
    ended = T[lang]['refund_ended'] if order.device and order.device.status == 'released' and order.kind == 'new' else ''
    if to == 'balance':
        _customer_mail(db, user, lang, 'refund_subject', 'refund_body_balance', 'refund', no=order.no, amount=usd(lang, amount),
                       balance=usd(lang, user.balance) if user.balance >= 0 else '−' + usd(lang, -user.balance), ended=ended,
                       link=link(lang, 'account/?tab=balance'))
    else:
        _customer_mail(db, user, lang, 'refund_subject', 'refund_body_original', 'refund', no=order.no, amount=usd(lang, amount),
                       ended=ended, link=link(lang, 'orders/?no=' + order.no))


def send_preorder_late(db, order):
    """A pre-order that missed its promised activation time."""
    user = order.user
    lang = lang_of(order.lang or user.lang)
    _customer_mail(db, user, lang, 'late_subject', 'late_body', 'late', no=order.no,
                   spec=spec(lang, order.model, order.chip, order.memory_gb, order.storage_gb), link=link(lang, 'orders/?no=' + order.no))


def send_autorenew(db, device, order=None, failed_reason=None, amount=0):
    """Automatic renewal from the balance: done (order) or not possible (failed_reason: funds | overdue | other)."""
    user = device.user
    lang = lang_of(user.lang)
    kw = dict(spec=spec(lang, device.model, device.chip, device.memory_gb, device.storage_gb), until=date(lang, device.ends_at),
              amount=usd(lang, order.total if order else amount), link=link(lang, 'account/'))
    if order:
        if not wants(user, 'service'):
            return
        _customer_mail(db, user, lang, 'autorenew_subject', 'autorenew_body', 'autorenew', **kw)
    else:
        _customer_mail(db, user, lang, 'autorenew_fail_subject', 'autorenew_fail_body', 'autorenew',
                       reason=T[lang]['reason_' + (failed_reason if failed_reason in ('funds', 'overdue') else 'other')], **kw)


def send_compensated(db, device, comp):
    """Rental time added after an outage (or by an admin)."""
    user = device.user
    if not wants(user, 'service'):
        return
    lang = lang_of(user.lang)
    kw = dict(spec=spec(lang, device.model, device.chip, device.memory_gb, device.storage_gb), hours=comp.hours,
              until=datetime_(lang, device.ends_at), link=link(lang, 'account/'), note='')
    if comp.kind == 'outage' and comp.outage_from and comp.outage_to:
        _customer_mail(db, user, lang, 'comp_subject', 'comp_body', 'compensated', start=datetime_(lang, comp.outage_from),
                       end=datetime_(lang, comp.outage_to), minutes=comp.minutes, **kw)
    else:
        _customer_mail(db, user, lang, 'comp_subject', 'comp_manual_body', 'compensated', **kw)


def send_reset_done(db, device):
    """The customer's Mac was reset to a fresh account: new passwords are on the account page."""
    user = device.user
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'reset_subject', 'reset_body', 'reset',
                   spec=spec(lang, device.model, device.chip, device.memory_gb, device.storage_gb), link=link(lang, 'account/'))


def send_expiry(db, device, expired):
    """A reminder before a rental ends (expired=False) or the notice on the day it ends."""
    from datetime import timedelta
    user = device.user
    if not expired and not wants(user, 'expiry'):
        return
    lang = lang_of(user.lang)
    key = 'expired' if expired else 'expiring'
    _customer_mail(db, user, lang, key + '_subject', key + '_body', key,
                   spec=spec(lang, device.model, device.chip, device.memory_gb, device.storage_gb), until=date(lang, device.ends_at),
                   keep=date(lang, device.ends_at + timedelta(days=settings.retention_days)), link=link(lang, 'account/'))


def notify_admin_security(db, what, actor, ip):
    _admin(db, '安全提醒：%s' % what[:60], '%s\n操作人：%s\nIP：%s\n时间：%s\n\n如果不是你们自己操作的，请立即检查后台账户。' % (
        what, actor, ip, datetime_('zh-CN', now())))


def notify_admin_hosting(db, req):
    _admin(db, '新的托管申请 #%d' % req.id,
           '设备：%s × %d\n配置：%s\n邮箱：%s\n联系方式：%s\n备注：%s' % (req.device_type, req.quantity, req.spec or '—', req.email,
                                                         req.contact or '—', req.note or '—'))


def send_api_decision(db, app, approved):
    """Tell the customer how the API application was decided, in the language it was written in."""
    lang = lang_of(app.lang)
    t = T[lang]
    note = t['note_line'].format(note=app.review_note.strip()) if app.review_note else ''
    kw = {'link': link(lang, 'account/?tab=api' if approved else 'support/'), 'docs': link(lang, 'developers/'), 'note': note}
    key = 'api_approved' if approved else 'api_rejected'
    queue(db, app.user.email, t[key + '_subject'], _compose(lang, key + '_body', **kw), key)


def send_overdue(db, user, due):
    lang = lang_of(user.lang)
    t = T[lang]
    kw = {'amount': usd(lang, -user.balance), 'due': date(lang, due), 'link': link(lang, 'account/?tab=balance')}
    queue(db, user.email, t['overdue_subject'], _compose(lang, 'overdue_body', **kw), 'overdue')


def notify_admin_api_application(db, app):
    _admin(db, '新的 API 申请 · %s' % app.user.email,
           '客户：%s\n公司或团队：%s\n网站：%s\n预计每月开通：%s 台\n联系方式：%s\n\n用途：\n%s\n\n审核：%s/admin/api' % (
               app.user.email, app.company or '—', app.website or '—', app.volume or '—', app.contact or '—', app.use_case[:3000], settings.site_url))


def notify_admin_topup(topup, user):
    db = object_session(topup)
    _admin(db, '充值到账 %s · %s' % (usd('zh-CN', topup.amount), user.email),
           '充值单 %s 已付款 %s（%s）。\n客户：%s\n充值后余额：%s' % (topup.no, cny('zh-CN', topup.amount_cny), usd('zh-CN', topup.amount),
                                                       user.email, usd('zh-CN', user.balance)))


CATEGORY_CN = {'connect': '无法连接', 'network': '网络与速度', 'hardware': '硬件或系统故障', 'ai': 'AI 订阅', 'billing': '账单与续费', 'other': '其他'}


def send_ticket_reply(ticket, reply):
    """The customer's copy of a staff reply, in the language the ticket was opened in."""
    db = object_session(ticket)
    lang = lang_of(ticket.lang)
    t = T[lang]
    kw = {'no': ticket.no, 'reply': reply.strip(), 'link': link(lang, 'account/?tab=tickets')}
    queue(db, ticket.user.email, t['ticket_subject'].format(**kw), _compose(lang, 'ticket_body', **kw), 'ticket')


def notify_admin_ticket(ticket, body, new):
    db = object_session(ticket)
    d = ticket.device
    dev = '%s（%s）' % (_cn_spec(d), '设备 #%d' % d.id) if d else '未指定设备'
    _admin(db, '%s %s · %s' % ('新工单' if new else '工单有新回复', ticket.no, CATEGORY_CN.get(ticket.category, ticket.category)),
           '客户：%s\n设备：%s\n\n%s\n\n处理：%s/admin/tickets/%s' % (ticket.user.email, dev, body.strip()[:3000], settings.site_url, ticket.no))


# ---------- sending ----------

def kick():
    """Wake the worker so a just-committed email (e.g. a verification code) goes out at once."""
    _wake.set()


def wait(seconds):
    _wake.wait(seconds)
    _wake.clear()


def _smtp():
    if settings.smtp_tls == 'ssl':
        s = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20, context=ssl.create_default_context())
    elif settings.smtp_tls == 'starttls':
        s = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
        s.starttls(context=ssl.create_default_context())
    elif settings.dev_mode and settings.smtp_tls == 'none':
        s = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
    else:
        raise RuntimeError('Invalid SMTP_TLS configuration')
    if settings.smtp_user:
        s.login(settings.smtp_user, settings.smtp_password or '')
    return s


def scrub(m):
    """Verification codes are not kept in the database once the email has gone out."""
    m.subject = re.sub(r'\d{6}', '••••••', m.subject)
    m.body = '(verification code email, content removed after sending)'


def _message(mail):
    subject = re.sub(r'\bmacyun\b(?![.])', BRAND, mail.subject)
    msg = EmailMessage()
    msg['From'] = formataddr((BRAND, settings.smtp_from))
    msg['To'] = mail.to
    msg['Subject'] = subject
    msg['Message-ID'] = make_msgid(domain=(settings.smtp_from or 'macyun.top').split('@')[-1])
    msg.set_content(mail.body)
    msg.add_alternative(render(subject, mail.body, mail.kind, settings.site_url), subtype='html')
    return msg


def deliver(db, limit=20):
    """Send queued mail. Without SMTP settings (development) the messages are only logged."""
    rows = db.execute(select(OutMail).where(OutMail.status == 'queued').order_by(OutMail.id).limit(limit)
                      .with_for_update(skip_locked=True)).scalars().all()
    if not rows:
        return 0
    conn = None
    sent = 0
    for m in rows:
        m.attempts += 1
        try:
            if settings.smtp_host:
                if conn is None:
                    conn = _smtp()
                conn.send_message(_message(m))
            else:
                log.info('mail (not sent, no SMTP) to=%s subject=%s\n%s', m.to, m.subject, m.body)
            m.status, m.sent_at, m.error = 'sent', now(), None
            sent += 1
            if m.kind == 'code':
                scrub(m)
        except Exception as e:                      # keep going; retry later, give up after 5 attempts
            log.warning('mail to %s failed: %s', m.to, e)
            m.error = str(e)[:500]
            if m.attempts >= 5:
                m.status = 'failed'
                if m.kind == 'code':
                    scrub(m)
            conn = None
    if conn is not None:
        try:
            conn.quit()
        except Exception:
            pass
    return sent
