"""Every customer email with made-up details, for the back office preview, test sends and the tests.
Each entry: (id, name in the back office, subject key, body key, kind, options)."""
from datetime import timedelta

from . import mail_render
from .mail_texts import T
from .mailer import _after_first, cny, date, datetime_, link, spec, usd
from .models import now

PAID = {'paid': True}
CATALOG = [
    # account
    ('code_register', '注册验证码', 'code_subject_register', 'code_body', 'code', {'code': True, 'account': False}),
    ('code_reset', '重设密码验证码', 'code_subject_reset', 'code_body', 'code', {'code': True, 'account': False}),
    ('welcome', '注册成功', 'welcome_subject', 'welcome_body', 'welcome', {'link': ''}),
    ('exists', '有人用已注册的邮箱注册', 'exists_subject', 'exists_body', 'exists', {'account': False}),
    # orders
    ('unpaid', '下单未付款提醒', 'unpaid_subject', 'unpaid_body', 'unpaid', {'link': 'orders'}),
    ('cancelled', '订单超时取消', 'cancelled_subject', 'cancelled_body', 'cancelled', {'link': ''}),
    ('cancelled_admin', '订单被后台取消', 'cancelled_subject', 'cancelled_admin_body', 'cancelled', {}),
    ('delivered', '付款成功并开通', 'delivered_subject', 'delivered_body', 'delivered', PAID),
    ('preorder', '付款成功，转为预定', 'preorder_subject', 'preorder_body', 'preorder', dict(PAID, link='orders')),
    ('ready', '预定的机器已开通', 'ready_subject', 'ready_body', 'delivered', PAID),
    ('late', '预定超时道歉', 'late_subject', 'late_body', 'late', {'link': 'orders'}),
    ('renewed', '续费成功', 'renewed_subject', 'renewed_body', 'renewed', PAID),
    ('ai_ready', 'AI 订阅已开通', 'ai_subject', 'ai_body', 'ai_ready', {}),
    # rental
    ('swapped', '换机', 'swap_subject', 'swap_body', 'swapped', {}),
    ('ends_changed', '到期时间调整', 'ends_subject', 'ends_body', 'ends_changed', {}),
    ('expiring', '到期提醒（可退订）', 'expiring_subject', 'expiring_body', 'expiring', {'pref': 'expiry'}),
    ('expired', '已到期', 'expired_subject', 'expired_body', 'expired', {}),
    ('wipe_soon', '数据清除前最后提醒', 'wipe_subject', 'wipe_body', 'wipe_soon', {}),
    ('released', '租用结束、机器回收', 'released_subject', 'released_body', 'released', {'link': ''}),
    ('autorenew', '自动续费成功（可退订）', 'autorenew_subject', 'autorenew_body', 'autorenew', {'pref': 'service'}),
    ('autorenew_fail', '自动续费失败', 'autorenew_fail_subject', 'autorenew_fail_body', 'autorenew', {}),
    ('compensated', '故障补偿（可退订）', 'comp_subject', 'comp_body', 'compensated', {'pref': 'service'}),
    ('reset', '机器重置完成', 'reset_subject', 'reset_body', 'reset', {}),
    # money
    ('topup', '充值到账', 'topup_subject', 'topup_body', 'topup', {'link': 'balance'}),
    ('refund_balance', '退款到余额', 'refund_subject', 'refund_body_balance', 'refund', {'link': 'balance'}),
    ('refund_original', '原路退款', 'refund_subject', 'refund_body_original', 'refund', {'link': 'orders'}),
    ('overdue', '欠费提醒', 'overdue_subject', 'overdue_body', 'overdue', {'link': 'balance'}),
    # support
    ('ticket_open', '工单已收到', 'ticket_open_subject', 'ticket_open_body', 'ticket_open', {'link': 'tickets'}),
    ('ticket', '工单有新回复', 'ticket_subject', 'ticket_body', 'ticket', {'link': 'tickets', 'quote': True}),
    ('hosting', '托管申请已收到', 'hosting_subject', 'hosting_body', 'hosting', {}),
    ('api_approved', 'API 申请通过', 'api_approved_subject', 'api_approved_body', 'api_approved', {'link': 'api'}),
    ('api_rejected', 'API 申请未通过', 'api_rejected_subject', 'api_rejected_body', 'api_rejected', {'link': 'support'}),
    # security
    ('signin', '新网络登录提醒（可退订）', 'signin_subject', 'signin_body', 'signin', {'pref': 'signin'}),
    ('pwchange', '密码已修改', 'pwchange_subject', 'pwchange_body', 'pwchange', {}),
    ('pwreset', '密码已重设', 'pwchange_subject', 'pwreset_body', 'pwchange', {}),
    ('totp_on', '开启两步验证', 'totp_on_subject', 'totp_on_body', 'totp', {}),
    ('totp_off', '关闭两步验证', 'totp_off_subject', 'totp_off_body', 'totp', {}),
    ('totp_reset', '客服关闭两步验证', 'totp_off_subject', 'totp_reset_body', 'totp', {}),
    ('key', '新建 API 密钥', 'key_subject', 'key_body', 'key', {'link': 'api'}),
    # cards
    ('card_preorder', '点卡付款成功，转为预定', 'card_pre_subject', 'card_pre_body', 'card_preorder', {'link': 'card', 'paid': True}),
    ('card_sent', '点卡已发货', 'card_sent_subject', 'card_sent_body', 'card_delivered', {'link': 'card', 'paid': True}),
    ('card_ready', '预定的点卡已发货', 'card_ready_subject', 'card_ready_body', 'card_delivered', {'link': 'card'}),
    ('card_replaced', '点卡已换卡', 'card_replaced_subject', 'card_replaced_body', 'card_replaced', {'link': 'card'}),
    ('card_refund_balance', '点卡退款到余额', 'card_refund_subject', 'card_refund_balance_body', 'card_refund', {'link': 'balance'}),
    ('card_refund_original', '点卡原路退款', 'card_refund_subject', 'card_refund_original_body', 'card_refund', {'link': 'card'}),
    # bought without an account
    ('guest_mac', '免注册购买的 Mac 已开通（邮箱还没注册）', 'delivered_subject', 'delivered_body', 'delivered', {'paid': True, 'guest': True}),
    ('guest_card', '免注册购买的点卡已发货（邮箱还没注册）', 'card_sent_subject', 'card_sent_body', 'card_delivered', {'link': 'card', 'paid': True, 'guest': True}),
    ('guest_known', '免注册购买，邮箱已有账户', 'card_sent_subject', 'card_sent_body', 'card_delivered', {'link': 'card', 'paid': True, 'known': True}),
]
BY_ID = {c[0]: c for c in CATALOG}
GROUPS = [('账户', 0, 4), ('订单与开通', 4, 13), ('租期', 13, 23), ('付款与余额', 23, 27), ('客服', 27, 32), ('安全', 32, 39), ('点卡', 39, 45), ('免注册购买', 45, len(CATALOG))]
LINKS = {'': '', 'orders': 'orders/?no=MB202612040042', 'card': 'cards/order/?no=CD202612050017', 'balance': 'account/?tab=balance', 'tickets': 'account/?tab=tickets',
         'api': 'account/?tab=api', 'support': 'support/'}
REPLY = {
    'zh-CN': '你好，我们查看了机器的网络，已经恢复正常。请重新连接试试，如果还有问题随时回复这个工单。',
    'zh-TW': '你好，我們檢查了機器的網路，現在已恢復正常。請重新連線試試，如果還有問題，隨時回覆這張工單。',
    'en': 'Hi, we checked the machine’s network and it’s back to normal. Please try connecting again, and reply here if anything is still off.',
    'ja': 'マシンのネットワークを確認し、正常に戻りました。お手数ですが、もう一度接続をお試しください。問題が続く場合は、このチケットにご返信ください。',
    'ko': '기기의 네트워크를 확인했으며 지금은 정상입니다. 다시 접속해 보시고, 문제가 계속되면 이 티켓에 답장해 주세요.',
    'es': 'Hola, hemos revisado la red del equipo y ya funciona con normalidad. Prueba a conectarte de nuevo y responde aquí si algo sigue fallando.',
    'pt': 'Olá, verificamos a rede da máquina e ela voltou ao normal. Tente se conectar de novo e responda aqui se algo ainda não estiver certo.',
    'fr': 'Bonjour, nous avons vérifié le réseau de la machine : tout est rentré dans l’ordre. Essayez de vous reconnecter et répondez ici si le problème persiste.',
    'de': 'Hallo, wir haben das Netzwerk der Maschine geprüft, es läuft wieder normal. Versuch bitte, dich neu zu verbinden, und antworte hier, falls noch etwas hakt.',
    'ru': 'Здравствуйте! Мы проверили сеть компьютера — всё снова работает. Попробуйте подключиться ещё раз и ответьте здесь, если проблема останется.',
}


def values(lang):
    t = T[lang]
    n = now()
    return dict(no='MB202612040042', spec=spec(lang, 'Mac mini', 'M4', 24, 512), until=date(lang, n + timedelta(days=30)),
                deadline=datetime_(lang, n + timedelta(minutes=15)), hours=72, ai='', support=link(lang, 'support/'), login=link(lang, 'login/'),
                amount=usd(lang, 10900), time=datetime_(lang, n), ip='203.0.113.24', agent='Chrome 131 · macOS 15.2', name='ci-runner',
                scope=t['scope_trade'], ips='203.0.113.0/24', balance=usd(lang, 25000), reason=t['reason_funds'], note='',
                keep=date(lang, n + timedelta(days=37)), start=datetime_(lang, n - timedelta(hours=2)), end=datetime_(lang, n - timedelta(minutes=83)),
                minutes=37, docs=link(lang, 'developers/'), due=date(lang, n + timedelta(days=3)), ended='', names='ChatGPT Plus',
                old=datetime_(lang, n + timedelta(days=20)), qty=3, code='482913',
                item='Claude Pro %s × 2' % ('1 个月' if lang == 'zh-CN' else '1 month'))


def render(lang, sid, to='customer@example.com', user_id=1):
    """(subject, plain text, HTML) for one catalog entry."""
    _, _, subject_key, body_key, kind, opt = BY_ID[sid]
    t = T[lang]
    kw = values(lang)
    kw['link'] = link(lang, LINKS[opt['link']] if 'link' in opt else 'account/')
    if sid == 'cancelled':
        kw['minutes'] = 30
    if opt.get('code'):
        kw['minutes'] = 10
    if kind.startswith('card'):
        kw['no'] = 'CD202612050017'
        kw['deadline'] = datetime_(lang, now() + timedelta(hours=72))
        kw['amount'] = usd(lang, 10000)
    if kind.startswith('ticket'):
        kw['no'] = 'T20261204381502'
    if sid == 'wipe_soon':
        kw['keep'] = datetime_(lang, now() + timedelta(days=1))
    if opt.get('quote'):
        kw['reply'] = mail_render.QUOTE
    subject = t[subject_key].format(**kw)
    body = t[body_key].format(**kw)
    if lang == 'ru':
        body = body.replace('г..', 'г.')
    if opt.get('paid'):
        body += '\n\n' + t['paid_line'].format(amount='%s (%s)' % (cny(lang, 78480), usd(lang, 10900)))
    if opt.get('guest'):
        body = _after_first(body, t['guest_note'].format(email=to, link=link(lang, 'register/')))
    if opt.get('known'):
        body = _after_first(body, t['guest_known_note'])
    footer = t['footer'].format(support=kw['support'])
    text, html = mail_render.compose(lang, to=to, subject=subject, hello=t['hello'], body=body, footer=footer, kind=kind,
                                     user_id=None if opt.get('account') is False else user_id, pref=opt.get('pref'),
                                     code=kw['code'] if opt.get('code') else None, quote=REPLY[lang] if opt.get('quote') else None,
                                     guest=bool(opt.get('guest')))
    return subject, text, html
