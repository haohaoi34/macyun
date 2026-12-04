"""Render the HTML alternative from the same content as the queued plain email."""

import re
from html import escape

from .mail_texts import T

BRAND = 'MacYun'
SIGNATURE = '\n\n—\n'
CODE = re.compile(r'\b[0-9]{6}\b')
BRAND_PREFIX = re.compile(r'^(?:MacYun\s+|[【\[]MacYun[】\]]\s*)')
FOOTER_ACTION = re.compile(r'^(.*[.!?。！？])\s*(.+)$')
TEXT_FONT = '-apple-system, BlinkMacSystemFont, Segoe UI, Arial, sans-serif'

ACTION_LABELS = {
    'zh-CN': ('登录账户', '查看设备', '查看订单', '查看余额', '管理 API 密钥', '查看工单', '查看 API 文档', '联系技术支持'),
    'zh-TW': ('登入帳號', '查看裝置', '查看訂單', '查看餘額', '管理 API 金鑰', '查看工單', '查看 API 文件', '聯絡技術支援'),
    'en': ('Sign in', 'View your devices', 'View your order', 'View your balance', 'Manage API keys', 'View your tickets', 'View API documentation', 'Contact support'),
    'ja': ('ログイン', 'デバイスを確認', '注文を確認', '残高を確認', 'APIキーを管理', 'チケットを確認', 'APIドキュメントを見る', 'サポートに問い合わせる'),
    'ko': ('로그인', '내 기기 보기', '주문 보기', '잔액 보기', 'API 키 관리', '티켓 보기', 'API 문서 보기', '고객 지원 문의'),
    'es': ('Iniciar sesión', 'Ver tus dispositivos', 'Ver tu pedido', 'Ver tu saldo', 'Gestionar claves de API', 'Ver tus incidencias', 'Ver la documentación de la API', 'Contactar con soporte'),
    'pt': ('Entrar', 'Ver seus dispositivos', 'Ver seu pedido', 'Ver seu saldo', 'Gerenciar chaves de API', 'Ver seus chamados', 'Ver a documentação da API', 'Falar com o suporte'),
    'fr': ('Se connecter', 'Voir vos appareils', 'Voir votre commande', 'Voir votre solde', 'Gérer les clés API', 'Voir vos tickets', 'Voir la documentation de l’API', 'Contacter le support'),
    'de': ('Anmelden', 'Deine Geräte ansehen', 'Deine Bestellung ansehen', 'Dein Guthaben ansehen', 'API-Schlüssel verwalten', 'Deine Tickets ansehen', 'API-Dokumentation ansehen', 'Support kontaktieren'),
    'ru': ('Войти', 'Посмотреть устройства', 'Посмотреть заказ', 'Посмотреть баланс', 'Управлять ключами API', 'Посмотреть обращения', 'Открыть документацию API', 'Связаться с поддержкой'),
}
ACTION_ROUTES = (
    ('login/', ''), ('account/', ''), ('orders/', 'no='), ('account/', 'tab=balance'),
    ('account/', 'tab=api'), ('account/', 'tab=tickets'), ('developers/', ''), ('support/', ''),
)
ACTION_KINDS = {
    'exists': (0,), 'signin': (0,), 'pwchange': (0,), 'delivered': (1,), 'renewed': (1,),
    'autorenew': (1,), 'compensated': (1,), 'reset': (1,), 'expiring': (1,), 'expired': (1,),
    'preorder': (2,), 'late': (2,), 'refund': (2, 3), 'topup': (3,), 'overdue': (3,),
    'key': (4,), 'ticket': (5,), 'api_approved': (4, 6), 'api_rejected': (7,),
}


def _customer_copy(body, origin):
    """Existing queued messages have the same localized footer as newly queued mail."""
    copy, separator, signature = body.rpartition(SIGNATURE)
    brand, _, footer = signature.partition('\n')
    if separator and brand in ('macyun', BRAND):
        for lang, strings in T.items():
            support = f'{origin}/{lang.lower()}/support/'
            if footer == strings['footer'].format(support=support):
                return lang, copy, footer.removesuffix(support).rstrip(' :：'), support
    return 'en', body, '', ''


def _actions(blocks, origin, lang, kind):
    prefix = f'{origin}/{lang.lower()}/'
    allowed = set(ACTION_KINDS.get(kind, ()))
    links = {}
    # The site-generated action follows customer-provided content in support replies.
    for block_index, lines in reversed(list(enumerate(blocks))):
        for line_index, line in reversed(list(enumerate(lines))):
            if not allowed:
                return links
            if not line.startswith(prefix):
                continue
            relative = line[len(prefix):]
            for index in sorted(allowed):
                path, query = ACTION_ROUTES[index]
                expected = path + ('?' + query if query else '')
                matches = re.fullmatch(re.escape(expected) + r'[\w-]+', relative, re.ASCII) if query == 'no=' else relative == expected
                if matches:
                    links[block_index, line_index] = ACTION_LABELS[lang][index]
                    allowed.remove(index)
                    break
    return links


def _button(href, label, primary):
    fill, ink = ('#0066cc', '#ffffff') if primary else ('#edf4fc', '#0055aa')
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 20px"><tr>'
        f'<td bgcolor="{fill}" style="border-radius:8px;mso-padding-alt:12px 20px;text-align:center">'
        f'<a href="{escape(href, quote=True)}" style="display:inline-block;padding:12px 20px;'
        f'color:{ink};font-size:15px;line-height:20px;font-weight:600;text-decoration:none">{escape(label)}</a>'
        '</td></tr></table>'
    )


def render(subject, body, kind, site_url):
    origin = site_url.rstrip('/')
    admin = kind == 'admin'
    lang, copy, footer, support = ('zh-CN', body, '', '') if admin else _customer_copy(body, origin)
    admin_url = origin + '/admin/'
    admin_suffix = '\n\n后台：' + admin_url
    admin_action = admin and copy.endswith(admin_suffix)
    if admin_action:
        copy = copy.removesuffix(admin_suffix)
    blocks = [block.splitlines() for block in copy.split('\n\n')]
    links = _actions(blocks, origin, lang, kind)
    heading = re.sub(r'^\[(?:MacYun|macyun) 后台\]\s*', '', subject) if admin else subject
    heading = BRAND_PREFIX.sub('', heading)
    match = CODE.search(subject) if kind == 'code' else None
    code = match.group() if match and match.group() in copy else ''
    if code and heading.endswith(code):
        heading = heading[:-len(code)].rstrip(' :：')

    paragraphs = []
    first_action = True
    for block_index, lines in enumerate(blocks):
        text_lines = []
        for line_index, line in enumerate(lines):
            label = links.get((block_index, line_index))
            if label:
                if text_lines:
                    paragraphs.append(_paragraph(text_lines))
                    text_lines = []
                paragraphs.append(_button(line, label, first_action))
                first_action = False
            else:
                text_lines.append(line)
        if text_lines:
            paragraphs.append(_paragraph(text_lines, code))
    if admin_action:
        paragraphs.append(_button(admin_url, '打开管理后台', True))

    foot_html = ''
    if footer:
        parts = FOOTER_ACTION.fullmatch(footer)
        note, help_text = parts.groups() if parts else ('', footer)
        foot_html = (
            '<tr><td style="padding:22px 0 0;border-top:1px solid #d4d4d9;color:#515154;'
            'font-size:13px;line-height:21px;overflow-wrap:anywhere">'
            f'{escape(note)} <a href="{escape(support, quote=True)}" '
            f'style="color:#0055aa;text-decoration:underline">{escape(help_text)}</a>'
            '</td></tr>'
        )
    return f"""<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(heading)}</title>
</head>
<body style="margin:0;padding:0;background-color:#f5f5f7;color:#1d1d1f">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#f5f5f7">
    <tr><td align="center" style="padding:26px 16px 32px;font-family:{TEXT_FONT}">
      <!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0"><tr><td><![endif]-->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px">
        <tr><td style="padding:0 4px 18px;color:#1d1d1f;font-size:22px;font-weight:700;letter-spacing:-.6px">{BRAND}</td></tr>
        <tr><td bgcolor="#ffffff" style="border:1px solid #e4e4e8;border-radius:16px;padding:28px 24px 22px;overflow-wrap:anywhere">
          <h1 style="margin:0 0 24px;color:#1d1d1f;font-size:30px;line-height:1.18;font-weight:700;letter-spacing:-.55px">{escape(heading)}</h1>
          {"".join(paragraphs)}
        </td></tr>
        <tr><td height="22" style="font-size:0;line-height:0">&nbsp;</td></tr>
        {foot_html}
      </table>
      <!--[if mso]></td></tr></table><![endif]-->
    </td></tr>
  </table>
</body>
</html>"""


def _paragraph(lines, code=''):
    content = '<br>'.join(escape(line) for line in lines)
    if code and code in content:
        mark = f'<strong style="color:#0055aa;font-size:24px;letter-spacing:2px;white-space:nowrap">{code}</strong>'
        content = content.replace(code, mark, 1)
        return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 20px">'
                '<tr><td bgcolor="#edf4fc" style="padding:16px;border-radius:10px;color:#1d1d1f;font-size:16px;line-height:27px">'
                f'{content}</td></tr></table>')
    return f'<p style="margin:0 0 18px;color:#1d1d1f;font-size:16px;line-height:1.6">{content}</p>'
