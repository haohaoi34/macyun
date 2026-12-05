"""Back-office notifications through a Telegram bot.

The admin sets the bot token and any number of recipients (a person, a group or a channel, by chat id) in the back
office, and picks for each recipient which events it gets. Messages are queued in tg_messages inside the transaction
of the event, so a rolled-back order never notifies, and the background worker sends them."""
import html
import json
import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session as DB, object_session

from . import store
from .config import settings
from .models import TgMessage, TgRecipient, now

log = logging.getLogger('macyun.notify')
API = 'https://api.telegram.org/bot%s/%s'
EVENTS = {
    'order': '新订单（配置、支付方式、现货或备货、网站或 API 下单、客户）',
    'renew': '续费到账',
    'stock': '预定订单已分配到机器',
    'topup': '充值到账',
    'card': '点卡订单（付款到账、转为预定、补货后已发卡）',
    'api': '新的 API 申请',
    'ticket': '工单（新建和客户回复）',
    'alert': '异常提醒（预定快超时、付款金额不符、客户欠费逾期、设备到期）',
    'security': '安全提醒（后台登录、调余额、改额度、手动收款、改支付设置、设管理员、程序报错、备份失败、对账不平）',
}
PAY = {'alipay': '支付宝', 'usdt': '加密货币 USDT', 'balance': '账户余额', 'wxpay': '微信支付'}
TERM = {1: '月付', 3: '季付', 6: '半年付', 12: '年付'}
e = html.escape


# ---------- formatting ----------

def _usd(c):
    sign = '-' if c < 0 else ''
    w, f = divmod(abs(int(c)), 100)
    return '%s$%s.%02d' % (sign, '{:,}'.format(w), f)


def _cny(f):
    w, r = divmod(int(f), 100)
    return '¥%s.%02d' % ('{:,}'.format(w), r)


def _size(gb):
    return '%dTB' % (gb // 1024) if gb >= 1024 and gb % 1024 == 0 else '%dGB' % gb


def _time(dt):
    from .mailer import datetime_
    return datetime_('zh-CN', dt) if dt else '—'


def _spec(x):
    return '%s · %s\n配置：%d 核 CPU / %d 核 GPU · %s 内存 · %s 固态' % (e(x.model), e(x.chip), x.cpu, x.gpu, _size(x.memory_gb), _size(x.storage_gb))


def _ai(order):
    if not order.ai:
        return '无'
    return '、'.join('%s %s%s' % (e(a.get('brand') or ''), e(a.get('name') or ''), '（含封号包赔）' if a.get('guard') else '') for a in order.ai)


def _payment(order):
    m = order.pay_method
    if m == 'alipay':
        return '支付宝 · %s · 实收 %s（汇率 %s）' % (_usd(order.total), _cny(order.total_cny), e(order.rate))
    if m == 'usdt':
        return '加密货币 USDT · %s%s' % (_usd(order.total), ' · 交易号 <code>%s</code>' % e(order.trade_no) if order.trade_no else '')
    if m == 'balance':
        u = order.user
        tail = '，欠费额度 %s' % _usd(u.credit_limit) if u.credit_limit else ''
        return '账户余额 · %s · 扣款后余额 %s%s' % (_usd(order.total), _usd(u.balance), tail)
    return '%s · %s' % (e(PAY.get(m, m)), _usd(order.total))


def _channel(order):
    if order.api_key_id:
        from .models import ApiKey
        k = object_session(order).get(ApiKey, order.api_key_id)
        return 'API · 密钥「%s」（%s…%s）' % (e(k.name), e(k.prefix), e(k.last4)) if k else 'API'
    return '网站'


def _customer(user, extra=''):
    parts = [e(user.email) + ('（未注册）' if user.status == 'guest' else '')]
    if user.contact:
        parts.append('联系方式 %s' % e(user.contact))
    return ' · '.join(parts) + extra


def _link(path, text='在后台查看'):
    return '<a href="%s/admin/%s">%s</a>' % (e(settings.site_url), e(path), text)


def order_text(order):
    """The full message for a paid order, new or renewal."""
    if order.kind == 'renew':
        d = order.device
        lines = ['🔁 <b>续费已到账</b>',
                 '订单号：<code>%s</code>' % e(order.no),
                 '设备：#%d%s' % (d.id, '（机器 %s）' % e(d.machine.label) if d and d.machine else '') if d else '设备：—',
                 '机型：' + _spec(order),
                 '续费时长：%d 个月（%s）' % (order.months, TERM.get(order.months, '')),
                 '新的到期时间：%s' % _time(d.ends_at if d else None)]
    else:
        if order.status == 'delivered':
            head = '🆕 <b>新订单 · 有现货，已自动开通</b>'
            dev = order.device
            stock = '有现货，已分配机器 %s（#%d）' % (e(dev.machine.label), dev.machine.id) if dev and dev.machine else '有现货，已开通'
        else:
            head = '📦 <b>新订单 · 无现货，需要备货</b>'
            stock = '无现货，已转为预定，最晚 %s 前开通（剩 %d 小时）' % (
                _time(order.deadline_at), max(0, int((order.deadline_at - now()).total_seconds() // 3600)) if order.deadline_at else 0)
        lines = [head,
                 '订单号：<code>%s</code>' % e(order.no),
                 '机型：' + _spec(order),
                 '租期：%d 个月（%s）' % (order.months, TERM.get(order.months, '')),
                 '库存：' + stock]
    lines += ['AI 订阅：' + _ai(order)]
    if order.discount_code:
        lines.append('折扣码：%s（-%s）' % (e(order.discount_code), _usd(order.discount)))
    lines += ['金额：%s' % _usd(order.total),
              '支付方式：' + _payment(order),
              '下单方式：' + _channel(order) + ('（免注册购买）' if order.guest else ''),
              '客户：' + _customer(order.user, ' · 语言 %s' % e(order.lang))
              + (' · 这单留的联系方式 %s' % e(order.contact) if order.contact and order.contact != order.user.contact else '')]
    if order.note:
        lines.append('备注：' + e(order.note[:300]))
    lines.append(_link('orders/' + order.no))
    return '\n'.join(lines)


# ---------- queueing ----------

def queue(db: DB, event, text):
    """One message per enabled recipient that subscribed to this event. Nothing happens without a bot token."""
    if event not in EVENTS or not store.get(db, 'tg_token'):
        return 0
    n = 0
    for r in db.execute(select(TgRecipient).where(TgRecipient.enabled.is_(True))).scalars():
        if event in (r.events or []):
            db.add(TgMessage(chat_id=r.chat_id, label=r.label, event=event, text=text[:4000]))
            n += 1
    return n


def order_paid(order):
    db = object_session(order)
    queue(db, 'renew' if order.kind == 'renew' else 'order', order_text(order))


def preorder_assigned(order, machine):
    queue(object_session(order), 'stock', '✅ <b>预定订单已分配到机器</b>\n订单号：<code>%s</code>\n机型：%s\n机器：%s（#%d）\n客户：%s\n%s' % (
        e(order.no), _spec(order), e(machine.label), machine.id, _customer(order.user), _link('orders/' + order.no)))


def topup_paid(topup, user):
    pay = '支付宝 · 实收 %s' % _cny(topup.amount_cny) if topup.pay_method == 'alipay' else '加密货币 USDT'
    queue(object_session(topup), 'topup', '💰 <b>充值到账 %s</b>\n充值单：<code>%s</code>\n支付方式：%s\n客户：%s\n充值后余额：%s\n%s' % (
        _usd(topup.amount), e(topup.no), pay, _customer(user), _usd(user.balance), _link('users/%d' % user.id)))


def _card_pay(o):
    if o.pay_method == 'alipay':
        return '支付宝 · 实收 %s' % _cny(o.total_cny)
    return PAY.get(o.pay_method, o.pay_method)


def card_paid(o):
    """A paid card order: delivered from stock, or waiting for cards."""
    if o.status == 'delivered':
        head, stock = '🎫 <b>点卡订单 · 有货，已自动发卡</b>', '已发卡'
    else:
        head = '🎫 <b>点卡订单 · 没货，已转为预定</b>'
        stock = '等待补货，最晚 %s 前发货（剩 %d 小时）' % (_time(o.deadline_at), max(0, int((o.deadline_at - now()).total_seconds() // 3600)) if o.deadline_at else 0)
    queue(object_session(o), 'card', '\n'.join([
        head, '订单号：<code>%s</code>' % e(o.no), '商品：%s %s × %d' % (e(o.product_name), e(o.sku_label), o.qty),
        '金额：%s' % _usd(o.total), '支付方式：' + _card_pay(o), '状态：' + stock]
        + (['下单方式：免注册购买'] if o.guest else [])
        + ['客户：' + _customer(o.user, ' · 语言 %s' % e(o.lang)) + (' · 这单留的联系方式 %s' % e(o.contact) if o.contact and o.contact != o.user.contact else ''),
           _link('cards/orders/' + o.no)]))


def card_filled(o):
    queue(object_session(o), 'card', '✅ <b>点卡预定已补货发卡</b>\n订单号：<code>%s</code>\n商品：%s %s × %d\n等了：%s\n客户：%s\n%s' % (
        e(o.no), e(o.product_name), e(o.sku_label), o.qty, _waited(o), _customer(o.user), _link('cards/orders/' + o.no)))


def _waited(o):
    if not o.paid_at or not o.delivered_at:
        return '—'
    m = int((o.delivered_at - o.paid_at).total_seconds() // 60)
    return '%d 小时 %d 分' % divmod(m, 60) if m >= 60 else '%d 分钟' % m


def api_application(db: DB, a):
    queue(db, 'api', '🔑 <b>新的 API 申请</b>\n客户：%s\n公司或团队：%s\n网站：%s\n预计每月开通：%s 台\n用途：%s\n%s' % (
        _customer(a.user), e(a.company or '—'), e(a.website or '—'), e(a.volume or '—'), e(a.use_case[:600]), _link('api', '去审核')))


def ticket(t, body, new):
    from .mailer import CATEGORY_CN
    queue(object_session(t), 'ticket', '%s <b>%s</b>\n工单：<code>%s</code> · %s\n客户：%s\n\n%s\n\n%s' % (
        '🛠', '新工单' if new else '工单有新回复', e(t.no), e(CATEGORY_CN.get(t.category, t.category)), _customer(t.user),
        e(body.strip()[:1200]), _link('tickets/' + t.no, '去处理')))


def alert(db: DB, text):
    queue(db, 'alert', '⚠️ ' + text)


def security(db: DB, text):
    import re
    logging.getLogger('macyun.security').warning(html.unescape(re.sub(r'<[^>]+>', '', text)).replace('\n', ' | ')[:2000])
    queue(db, 'security', '🛡 ' + text)


_throttle = {}


def security_once(key, text, minutes=10):
    """A security message from outside a request (errors, failed backups), at most once per key every few minutes.
    Opens its own database session, so it also works when the request's transaction has failed."""
    import time
    t = time.monotonic()
    if t - _throttle.get(key, -1e9) < minutes * 60:
        return
    _throttle[key] = t
    from .db import SessionLocal
    db = SessionLocal()
    try:
        security(db, text)
        db.commit()
    except Exception:
        db.rollback()
        log.exception('could not queue a security message')
    finally:
        db.close()


# ---------- the Bot API ----------

class TgError(Exception):
    def __init__(self, message, retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


def call(token, method, payload=None, timeout=10):
    from . import net
    try:
        data = net.fetch_json('POST', API % (token, method), json_body=payload or {}, timeout=timeout)
    except net.NetError as ex:
        raise TgError('无法连接 Telegram（%s）' % str(ex).replace(token, '***'))
    if not isinstance(data, dict):
        raise TgError('Telegram 返回了无法识别的内容')
    if not data.get('ok'):
        params = data.get('parameters') or {}
        raise TgError(str(data.get('description') or 'Telegram 返回错误')[:300], params.get('retry_after'))
    return data.get('result')


def send_now(token, chat_id, text):
    return call(token, 'sendMessage', {'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML', 'disable_web_page_preview': True})


def deliver(db: DB, limit=20):
    """Send queued messages. Failed ones are retried up to five times, a minute or more apart."""
    token = store.get(db, 'tg_token')
    if not token:
        return 0
    t = now()
    rows = db.execute(select(TgMessage).where(TgMessage.status == 'queued').order_by(TgMessage.id).limit(limit)).scalars().all()
    sent = 0
    for m in rows:
        if m.attempts and m.sent_at and m.sent_at > t:      # sent_at doubles as "not before" while waiting to retry
            continue
        try:
            send_now(token, m.chat_id, m.text)
            m.status, m.sent_at, m.error = 'sent', now(), None
            sent += 1
        except TgError as ex:
            m.attempts += 1
            m.error = str(ex).replace(token, '***')[:500]
            if m.attempts >= 5:
                m.status = 'failed'
            else:
                m.sent_at = now() + timedelta(seconds=max(60, int(ex.retry_after or 0)))
            if ex.retry_after:
                break                                         # Telegram asked us to slow down
    return sent


def discover(token):
    """Chats that recently wrote to the bot or added it to a group: [{id, type, title}]. Telegram keeps these for
    24 hours, so send the bot a message (or any message in the group) right before."""
    out = {}
    for u in call(token, 'getUpdates', {'limit': 100, 'timeout': 0}) or []:
        for key in ('message', 'channel_post', 'my_chat_member', 'edited_message'):
            c = (u.get(key) or {}).get('chat')
            if c and 'id' in c:
                title = c.get('title') or ' '.join(x for x in (c.get('first_name'), c.get('last_name')) if x) or c.get('username') or ''
                out[str(c['id'])] = {'id': str(c['id']), 'type': c.get('type', ''), 'title': title,
                                     'username': c.get('username') or ''}
    return list(out.values())
