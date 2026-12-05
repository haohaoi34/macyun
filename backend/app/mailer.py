"""Emails. Messages are written to the out_mail table inside the current transaction and sent by the background
worker (tasks.py) after commit. Customer emails use the order's language; admin alerts are in Chinese.
Every message has a plain-text part and an HTML part (mail_render); emails a customer can switch off carry a
one-click unsubscribe link and header."""
import logging
import re
import smtplib
import ssl
import threading
from datetime import timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from sqlalchemy import or_, select
from sqlalchemy.orm import object_session

from . import mail_render
from .config import settings
from .mail_template import BRAND, render as render_legacy_mail
from .mail_texts import CNY, MONTHS, SIZE, T, USD, ZONE
from .models import MailSuppression, OutMail, now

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

def suppressed(db, email):
    return bool(email) and db.get(MailSuppression, email.strip().lower()) is not None


def suppress(db, email, reason, source='bounce'):
    e = (email or '').strip().lower()
    if e and db.get(MailSuppression, e) is None:
        db.add(MailSuppression(email=e, reason=(reason or '')[:300], source=source))
        db.flush()                                  # so a second bounce in the same batch finds it


def queue(db, to, subject, body, kind, html=None, user_id=None, pref=None):
    if not to:
        return
    m = OutMail(to=to, subject=subject[:255], body=body, html=html, kind=kind, user_id=user_id, pref=pref)
    if kind not in ('code', 'admin') and suppressed(db, to):
        m.status, m.error = 'suppressed', '这个地址之前退信或被停止发送，没有发出'
    db.add(m)


def _body(lang, key, **kw):
    kw.setdefault('support', link(lang, 'support/'))
    text = re.sub(r'\bmacyun\b(?![.])', BRAND, T[lang][key]).format(**kw)
    if lang == 'ru':
        text = text.replace('г..', 'г.')      # a date ("4 января 2027 г.") at the end of a sentence
    return text


GUEST_SKIP = ('code', 'exists', 'welcome')


def _after_first(body, note):
    """note as the second paragraph: the opening one stays first (and stays the inbox preview)."""
    first, _, rest = body.partition('\n\n')
    return first + '\n\n' + note + ('\n\n' + rest if rest else '')


def _send(db, to, lang, subject, body, kind, user=None, pref=None, code=None, quote=None):
    """One customer email: plain text and HTML, with the account's email-settings link when there is an account. To an
    address that has only bought without an account, the email also says how to sign up and find what it bought."""
    uid = None
    guest = user is not None and user.status == 'guest'
    if user is not None:
        if user.id is None:
            db.flush()
        uid = user.id
        if guest and kind not in GUEST_SKIP:
            body = _after_first(body, T[lang]['guest_note'].format(email=to, link=link(lang, 'register/')))   # before "sign in to see…"
    footer = T[lang]['footer'].format(support=link(lang, 'support/'))
    text, html = mail_render.compose(lang, to=to, subject=subject, hello=T[lang]['hello'], body=body, footer=footer, kind=kind,
                                     user_id=uid, pref=pref, code=code, quote=quote, guest=guest)
    queue(db, to, subject, text, kind, html=html, user_id=uid, pref=pref)


def send_code(db, email, lang, purpose, code, minutes=10):
    lang = lang_of(lang)
    _send(db, email, lang, T[lang]['code_subject_' + purpose].format(code=code), _body(lang, 'code_body', code=code, minutes=minutes),
          'code', code=code)


def _order_mail(order, kind, subject_key=None, body_key=None):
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
    body = _body(lang, body_key or kind + '_body', **kw)
    if order.guest and user.status != 'guest' and kind in ('delivered', 'preorder'):
        body = _after_first(body, t['guest_known_note'])
    if order.pay_method == 'balance':
        paid = t['paid_balance'].format(amount=usd(lang, order.total))
    else:
        paid = t['paid_line'].format(amount='%s (%s)' % (cny(lang, order.total_cny), usd(lang, order.total)))
    _send(db, user.email, lang, t[subject_key or kind + '_subject'].format(**kw), body + '\n\n' + paid, kind, user=user)


def send_delivered(order, preorder=False):
    """The Mac is ready. A pre-order that waited for stock gets its own wording ("your pre-ordered Mac is ready")."""
    if preorder:
        _order_mail(order, 'delivered', 'ready_subject', 'ready_body')
    else:
        _order_mail(order, 'delivered')


def send_preorder(order):
    _order_mail(order, 'preorder')


# ---------- card orders: the codes themselves never go by email ----------

def _card_item(o, lang):
    from . import optlabel
    return '%s %s × %d' % (o.product_name if lang == 'zh-CN' else o.product_name_en, optlabel.label(o.sku_label, o.sku_label_en, lang), o.qty)


def _card_mail(o, subject_key, body_key, kind, paid=False, **kw):
    db = object_session(o)
    lang = lang_of(o.lang)
    t = T[lang]
    kw = dict({'no': o.no, 'item': _card_item(o, lang), 'link': link(lang, 'cards/order/?no=' + o.no)}, **kw)
    if o.deadline_at:
        kw.setdefault('deadline', datetime_(lang, o.deadline_at))
    body = _body(lang, body_key, **kw)
    if o.guest and o.user.status != 'guest' and kind in ('card_preorder', 'card_delivered'):
        body = _after_first(body, t['guest_known_note'])
    if paid:
        if o.pay_method == 'balance':
            body += '\n\n' + t['paid_balance'].format(amount=usd(lang, o.total))
        elif o.pay_method == 'alipay':
            body += '\n\n' + t['paid_line'].format(amount='%s (%s)' % (cny(lang, o.total_cny), usd(lang, o.total)))
        else:
            body += '\n\n' + t['paid_line'].format(amount=usd(lang, o.total))
    _send(db, o.user.email, lang, t[subject_key].format(**kw), body, kind, user=o.user)


def send_card_preorder(o):
    _card_mail(o, 'card_pre_subject', 'card_pre_body', 'card_preorder', paid=True)


def send_card_delivered(o, preorder=False):
    if preorder:
        _card_mail(o, 'card_ready_subject', 'card_ready_body', 'card_delivered')
    else:
        _card_mail(o, 'card_sent_subject', 'card_sent_body', 'card_delivered', paid=True)


def send_card_replaced(o):
    _card_mail(o, 'card_replaced_subject', 'card_replaced_body', 'card_replaced')


def send_card_refunded(o, amount, to_balance):
    lang = lang_of(o.lang)
    _card_mail(o, 'card_refund_subject', 'card_refund_balance_body' if to_balance else 'card_refund_original_body', 'card_refund',
               amount=usd(lang, amount), **({'link': link(lang, 'account/?tab=balance')} if to_balance else {}))


def send_renewed(order):
    _order_mail(order, 'renewed')


def _spec_of(lang, x):
    return spec(lang, x.model, x.chip, x.memory_gb, x.storage_gb)


def send_unpaid(db, order):
    """Halfway through the payment window: the order is still unpaid and will be cancelled at the deadline."""
    user = order.user
    lang = lang_of(order.lang or user.lang)
    _customer_mail(db, user, lang, 'unpaid_subject', 'unpaid_body', 'unpaid', no=order.no, spec=_spec_of(lang, order),
                   amount=usd(lang, order.total), deadline=datetime_(lang, order.created_at + timedelta(minutes=settings.unpaid_minutes)),
                   link=link(lang, 'orders/?no=' + order.no))


def send_cancelled(db, order, by_admin=False):
    """An unpaid order was cancelled: automatically at the end of the payment window, or by an admin."""
    user = order.user
    lang = lang_of(order.lang or user.lang)
    _customer_mail(db, user, lang, 'cancelled_subject', 'cancelled_admin_body' if by_admin else 'cancelled_body', 'cancelled',
                   no=order.no, spec=_spec_of(lang, order), minutes=settings.unpaid_minutes, link=link(lang, ''))


def send_ai_ready(db, device, names):
    user = device.user
    lang = lang_of(user.lang)
    sep = '、' if lang in ('zh-CN', 'zh-TW', 'ja') else ', '
    _customer_mail(db, user, lang, 'ai_subject', 'ai_body', 'ai_ready', names=sep.join(names), spec=_spec_of(lang, device),
                   link=link(lang, 'account/'))


def send_swapped(db, device):
    """The rental moved to another machine: new IP and connection details, files stay behind."""
    user = device.user
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'swap_subject', 'swap_body', 'swapped', spec=_spec_of(lang, device), until=date(lang, device.ends_at),
                   link=link(lang, 'account/'))


def send_ends_changed(db, device, old):
    user = device.user
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'ends_subject', 'ends_body', 'ends_changed', spec=_spec_of(lang, device),
                   until=datetime_(lang, device.ends_at), old=datetime_(lang, old) if old else '—', link=link(lang, 'account/'))


def send_wipe_soon(db, device):
    """About a day before an ended rental's data is erased: the last chance to renew."""
    user = device.user
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'wipe_subject', 'wipe_body', 'wipe_soon', spec=_spec_of(lang, device), until=date(lang, device.ends_at),
                   keep=datetime_(lang, device.ends_at + timedelta(days=settings.retention_days)), link=link(lang, 'account/'))


def send_released(db, device):
    user = device.user
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'released_subject', 'released_body', 'released', spec=_spec_of(lang, device), link=link(lang, ''))


def send_ticket_opened(ticket):
    db = object_session(ticket)
    lang = lang_of(ticket.lang)
    _customer_mail(db, ticket.user, lang, 'ticket_open_subject', 'ticket_open_body', 'ticket_open', no=ticket.no,
                   link=link(lang, 'account/?tab=tickets'))


def send_hosting_received(db, req, user):
    """Only to a signed-in customer who used their own (verified) address: the form is public, and a confirmation to any
    address typed into it would let anyone send our mail to strangers."""
    if user is None or (req.email or '').strip().lower() != user.email.lower():
        return
    lang = lang_of(req.lang)
    _send(db, req.email, lang, T[lang]['hosting_subject'], _body(lang, 'hosting_body', qty=req.quantity), 'hosting', user=user)


def send_welcome(db, user):
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'welcome_subject', 'welcome_body', 'welcome', link=link(lang, ''))


def _admin(db, subject, body):
    if settings.admin_email:
        subject = '[macyun 后台] ' + subject
        body = body + '\n\n打开后台：\n%s/admin/' % settings.site_url
        text, html = mail_render.compose('zh-CN', to=settings.admin_email, subject=subject, hello=None, body=body, footer='', kind='admin',
                                         admin=True)
        queue(db, settings.admin_email, subject, text, 'admin', html=html)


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

def _customer_mail(db, user, lang, subject_key, body_key, kind, pref=None, **kw):
    lang = lang_of(lang)
    kw.setdefault('login', link(lang, 'login/'))
    account = None if isinstance(user, str) else user
    _send(db, user if account is None else account.email, lang, T[lang][subject_key].format(**kw), _body(lang, body_key, **kw), kind,
          user=account, pref=pref)


def send_account_exists(db, email, lang):
    """Someone asked for a sign-up code for an address that already has an account. The answer on the website is the
    same as for a new address, so nobody can find out which addresses are registered."""
    _customer_mail(db, email, lang, 'exists_subject', 'exists_body', 'exists')


# E-mails a customer can switch off (email settings page, or the unsubscribe link in each of these emails). Everything
# else (codes, password and two-step changes, payments, failures, the notice that a rental has ended) is always sent.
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
    _customer_mail(db, user, lang, 'signin_subject', 'signin_body', 'signin', pref='signin', time=datetime_(lang, now()), ip=ip or '?',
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


def _balance(lang, cents):
    return usd(lang, cents) if cents >= 0 else '−' + usd(lang, -cents)


def send_topup_paid(db, topup, user):
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'topup_subject', 'topup_body', 'topup', amount=usd(lang, topup.amount), no=topup.no,
                   balance=_balance(lang, user.balance), link=link(lang, 'account/?tab=balance'))


def send_refunded(db, order, amount, to):
    """A refund an admin made: to the account balance or back through the payment gateway."""
    user = order.user
    lang = lang_of(user.lang)
    ended = T[lang]['refund_ended'] if order.device and order.device.status == 'released' and order.kind == 'new' else ''
    if to == 'balance':
        _customer_mail(db, user, lang, 'refund_subject', 'refund_body_balance', 'refund', no=order.no, amount=usd(lang, amount),
                       balance=_balance(lang, user.balance), ended=ended, link=link(lang, 'account/?tab=balance'))
    else:
        _customer_mail(db, user, lang, 'refund_subject', 'refund_body_original', 'refund', no=order.no, amount=usd(lang, amount),
                       ended=ended, link=link(lang, 'orders/?no=' + order.no))


def send_preorder_late(db, order):
    """A pre-order that missed its promised activation time."""
    user = order.user
    lang = lang_of(order.lang or user.lang)
    _customer_mail(db, user, lang, 'late_subject', 'late_body', 'late', no=order.no, spec=_spec_of(lang, order),
                   link=link(lang, 'orders/?no=' + order.no))


def send_autorenew(db, device, order=None, failed_reason=None, amount=0):
    """Automatic renewal from the balance: done (order) or not possible (failed_reason: funds | overdue | other)."""
    user = device.user
    lang = lang_of(user.lang)
    kw = dict(spec=_spec_of(lang, device), until=date(lang, device.ends_at), amount=usd(lang, order.total if order else amount),
              link=link(lang, 'account/'))
    if order:
        if not wants(user, 'service'):
            return
        _customer_mail(db, user, lang, 'autorenew_subject', 'autorenew_body', 'autorenew', pref='service', **kw)
    else:
        _customer_mail(db, user, lang, 'autorenew_fail_subject', 'autorenew_fail_body', 'autorenew',
                       reason=T[lang]['reason_' + (failed_reason if failed_reason in ('funds', 'overdue') else 'other')], **kw)


def send_compensated(db, device, comp):
    """Rental time added after an outage (or by an admin)."""
    user = device.user
    if not wants(user, 'service'):
        return
    lang = lang_of(user.lang)
    kw = dict(spec=_spec_of(lang, device), hours=comp.hours, until=datetime_(lang, device.ends_at), link=link(lang, 'account/'), note='')
    if comp.kind == 'outage' and comp.outage_from and comp.outage_to:
        _customer_mail(db, user, lang, 'comp_subject', 'comp_body', 'compensated', pref='service', start=datetime_(lang, comp.outage_from),
                       end=datetime_(lang, comp.outage_to), minutes=comp.minutes, **kw)
    else:
        _customer_mail(db, user, lang, 'comp_subject', 'comp_manual_body', 'compensated', pref='service', **kw)


def send_reset_done(db, device):
    """The customer's Mac was reset to a fresh account: new passwords are on the account page."""
    user = device.user
    lang = lang_of(user.lang)
    _customer_mail(db, user, lang, 'reset_subject', 'reset_body', 'reset', spec=_spec_of(lang, device), link=link(lang, 'account/'))


def send_expiry(db, device, expired):
    """A reminder before a rental ends (expired=False) or the notice on the day it ends."""
    user = device.user
    if not expired and not wants(user, 'expiry'):
        return
    lang = lang_of(user.lang)
    key = 'expired' if expired else 'expiring'
    _customer_mail(db, user, lang, key + '_subject', key + '_body', key, pref=None if expired else 'expiry',
                   spec=_spec_of(lang, device), until=date(lang, device.ends_at),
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
    _send(db, app.user.email, lang, t[key + '_subject'], _body(lang, key + '_body', **kw), key, user=app.user)


def send_overdue(db, user, due):
    lang = lang_of(user.lang)
    kw = {'amount': usd(lang, -user.balance), 'due': date(lang, due), 'link': link(lang, 'account/?tab=balance')}
    _send(db, user.email, lang, T[lang]['overdue_subject'], _body(lang, 'overdue_body', **kw), 'overdue', user=user)


def notify_admin_api_application(db, app):
    _admin(db, '新的 API 申请 · %s' % app.user.email,
           '客户：%s\n公司或团队：%s\n网站：%s\n预计每月开通：%s 台\n联系方式：%s\n\n用途：\n%s' % (
               app.user.email, app.company or '—', app.website or '—', app.volume or '—', app.contact or '—', app.use_case[:3000]))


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
    kw = {'no': ticket.no, 'reply': mail_render.QUOTE, 'link': link(lang, 'account/?tab=tickets')}
    _send(db, ticket.user.email, lang, t['ticket_subject'].format(**kw), _body(lang, 'ticket_body', **kw), 'ticket', user=ticket.user,
          quote=reply.strip())


def notify_admin_ticket(ticket, body, new):
    db = object_session(ticket)
    d = ticket.device
    dev = '%s（%s）' % (_cn_spec(d), '设备 #%d' % d.id) if d else '未指定设备'
    _admin(db, '%s %s · %s' % ('新工单' if new else '工单有新回复', ticket.no, CATEGORY_CN.get(ticket.category, ticket.category)),
           '客户：%s\n设备：%s\n\n%s\n\n处理：%s/admin/tickets/%s' % (ticket.user.email, dev, body.strip()[:3000], settings.site_url, ticket.no))


# ---------- sending ----------

RETRY_MINUTES = (1, 5, 15, 60, 180)        # waits before attempts 2-6 after a temporary failure; then it is marked failed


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
    m.html = None


def message(m):
    """The MIME message for one out_mail row: plain text first, HTML as the alternative clients prefer."""
    subject = re.sub(r'\bmacyun\b(?![.])', BRAND, m.subject)
    msg = EmailMessage()
    msg['From'] = formataddr((BRAND, settings.smtp_from or 'no-reply@macyun.top'))
    msg['To'] = m.to
    msg['Subject'] = subject
    msg['Date'] = formatdate(usegmt=True)
    msg['Message-ID'] = make_msgid(domain=(settings.smtp_from or 'macyun.top').split('@')[-1])
    msg['Auto-Submitted'] = 'auto-generated'                # RFC 3834: no out-of-office replies to these
    msg['X-Auto-Response-Suppress'] = 'All'
    msg['Feedback-ID'] = '%s:macyun' % m.kind
    if m.pref and m.user_id:                                # RFC 8058 one-click unsubscribe (Gmail, Outlook, Apple Mail)
        msg['List-Unsubscribe'] = '<%s>' % mail_render.unsubscribe_url(m.user_id, m.pref)
        msg['List-Unsubscribe-Post'] = 'List-Unsubscribe=One-Click'
    msg.set_content(m.body)
    html = m.html or render_legacy_mail(subject, m.body, m.kind, settings.site_url)
    msg.add_alternative(html, subtype='html')
    return msg


def _verdict(e):
    """(give up now, the address itself is bad). A 5xx answer to the recipient means the mailbox does not exist; a 5xx
    to the message itself will not change on a retry. Connection, sign-in and 4xx problems are worth retrying."""
    if isinstance(e, smtplib.SMTPRecipientsRefused):
        codes = [c for c, _ in e.recipients.values()]
        bad = bool(codes) and all(500 <= c < 600 for c in codes)
        return bad, bad
    if isinstance(e, smtplib.SMTPDataError) and 500 <= e.smtp_code < 600:
        return True, False
    return False, False


def deliver(db, limit=20):
    """Send queued mail that is due. Without SMTP settings (development) the messages are only logged."""
    t = now()
    rows = db.execute(select(OutMail).where(OutMail.status == 'queued', or_(OutMail.next_try_at.is_(None), OutMail.next_try_at <= t))
                      .order_by(OutMail.id).limit(limit).with_for_update(skip_locked=True)).scalars().all()
    if not rows:
        return 0
    conn = None
    sent = 0
    for m in rows:
        if m.kind not in ('code', 'admin') and suppressed(db, m.to):
            m.status, m.error = 'suppressed', '这个地址之前退信或被停止发送，没有发出'
            continue
        m.attempts += 1
        try:
            if settings.smtp_host:
                if conn is None:
                    conn = _smtp()
                conn.send_message(message(m))
            else:
                log.info('mail (not sent, no SMTP) to=%s subject=%s\n%s', m.to, m.subject, m.body)
            m.status, m.sent_at, m.error, m.next_try_at = 'sent', now(), None, None
            sent += 1
            if m.kind == 'code':
                scrub(m)
        except Exception as e:
            give_up, bounce = _verdict(e)
            log.warning('mail to %s failed: %s', m.to, e)
            m.error = str(e)[:500]
            if bounce:
                suppress(db, m.to, m.error)
            if give_up or m.attempts > len(RETRY_MINUTES):
                m.status, m.next_try_at = 'failed', None
                if m.kind == 'code':
                    scrub(m)
            else:
                m.next_try_at = now() + timedelta(minutes=RETRY_MINUTES[m.attempts - 1])
            if conn is not None and not isinstance(e, smtplib.SMTPRecipientsRefused):
                try:                                        # the connection may be broken: open a new one
                    conn.close()
                except Exception:
                    pass
                conn = None
    if conn is not None:
        try:
            conn.quit()
        except Exception:
            pass
    return sent
