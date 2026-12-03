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
    body = t[key_body].format(**kw)
    return '%s\n\n%s\n\n—\nmacyun\n%s' % (t['hello'], body, t['footer'].format(**kw))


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
           '订单 %s 已付款 %s（%s）。\n配置：%s，%d 个月\nAI 订阅：%s\n客户：%s，联系方式：%s\n状态：%s' % (
               order.no, cny('zh-CN', order.total_cny), usd('zh-CN', order.total), _cn_spec(order), order.months, ai,
               order.user.email, order.contact or '—', state) +
           ('\n\n请在机器上开通 AI 订阅，然后在后台订单页标记为已开通。' if order.ai else ''))


def notify_admin_deadline(order):
    db = object_session(order)
    _admin(db, '预定即将超时 %s' % order.no,
           '预定订单 %s（%s）需在 %s 前开通，目前还没有分配机器。\n请尽快在「机器库存」添加一台相同配置的机器，系统会自动分配。' % (
               order.no, _cn_spec(order), datetime_('zh-CN', order.deadline_at)))


def notify_admin_login(db, user, ip, agent):
    _admin(db, '后台登录提醒：%s' % user.email,
           '%s 于 %s 登录了后台。\nIP：%s\n浏览器：%s\n\n如果不是你本人，请立即修改这个账户的密码，并在「账户安全」里退出其他设备。' % (
               user.email, datetime_('zh-CN', now()), ip, (agent or '')[:160]))


def notify_admin_hosting(db, req):
    _admin(db, '新的托管申请 #%d' % req.id,
           '设备：%s × %d\n配置：%s\n邮箱：%s\n联系方式：%s\n备注：%s' % (req.device_type, req.quantity, req.spec or '—', req.email,
                                                         req.contact or '—', req.note or '—'))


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
    else:
        s = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
        if settings.smtp_tls == 'starttls':
            s.starttls(context=ssl.create_default_context())
    if settings.smtp_user:
        s.login(settings.smtp_user, settings.smtp_password or '')
    return s


def scrub(m):
    """Verification codes are not kept in the database once the email has gone out."""
    m.subject = re.sub(r'\d{6}', '••••••', m.subject)
    m.body = '(verification code email, content removed after sending)'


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
                msg = EmailMessage()
                msg['From'] = formataddr(('macyun', settings.smtp_from))
                msg['To'] = m.to
                msg['Subject'] = m.subject
                msg['Message-ID'] = make_msgid(domain=(settings.smtp_from or 'macyun.top').split('@')[-1])
                msg.set_content(m.body)
                conn.send_message(msg)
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
