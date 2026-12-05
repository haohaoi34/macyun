"""Receipts. Every order and card order paid with money (gateway, balance, or recorded by an admin as paid outside the
site) and every top-up gets one numbered receipt when it is paid: MY-<year>-<6 digits>, without gaps within a year. The customer's
billing details (Account -> Settings) and our own (back office 运营设置) are copied in at that moment, so a receipt
never changes afterwards; refunds are shown on it as they happen.

The customer opens a receipt from My Devices and prints it or saves it as PDF from the browser, in any of the ten
languages. The Chinese versions say plainly that it is a payment receipt, not a VAT invoice (发票 / 統一發票)."""
import hashlib
import base64
import html

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session as DB

from . import mailer, optlabel, store
from .models import CardOrder, Invoice, Order, Setting, TopUp, User, now

PREFIX = 'MY'

S = {
    'zh-CN': dict(title='收据', no='收据编号', issued='开具日期', paid='付款时间', seller='收款方', buyer='付款方', tax='税号', order='订单号',
                  item='项目', amount='金额', rent='Mac 整机租用：{spec}，{term}', renew='Mac 续费：{spec}，{term}',
                  code='折扣码 {code}', member='会员折扣', ai='AI 订阅：{name}，{term}', guard='，含账号保障', ai_member='AI 订阅会员折扣',
                  topup='账户余额充值', total='实付金额', method='付款方式', cny='按汇率 {rate} 实收 {cny}', refunded='已退款', net='退款后实收',
                  usd='金额以美元计。', print='打印或保存为 PDF', legal='本收据是付款凭证，不是增值税发票。', email='邮箱',
                  m={'alipay': '支付宝', 'usdt': 'USDT（加密货币）', 'balance': '账户余额', 'manual': '线下付款', 'wxpay': '微信支付'},
                  months={1: '1 个月', 3: '3 个月', 6: '6 个月', 12: '12 个月'}, mo='{n} 个月'),
    'zh-TW': dict(title='收據', no='收據編號', issued='開立日期', paid='付款時間', seller='收款方', buyer='付款方', tax='統一編號', order='訂單編號',
                  item='項目', amount='金額', rent='Mac 整機租用：{spec}，{term}', renew='Mac 續約：{spec}，{term}',
                  code='折扣碼 {code}', member='會員折扣', ai='AI 訂閱：{name}，{term}', guard='，含帳號保障', ai_member='AI 訂閱會員折扣',
                  topup='帳戶餘額儲值', total='實付金額', method='付款方式', cny='依匯率 {rate} 實收 {cny}', refunded='已退款', net='退款後實收',
                  usd='金額以美元計。', print='列印或儲存為 PDF', legal='本收據為付款憑證，並非統一發票。', email='電子郵件',
                  m={'alipay': '支付寶', 'usdt': 'USDT（加密貨幣）', 'balance': '帳戶餘額', 'manual': '線下付款', 'wxpay': '微信支付'},
                  months={1: '1 個月', 3: '3 個月', 6: '6 個月', 12: '12 個月'}, mo='{n} 個月'),
    'en': dict(title='Receipt', no='Receipt no.', issued='Date issued', paid='Paid on', seller='From', buyer='Billed to', tax='Tax ID', order='Order no.',
               item='Description', amount='Amount', rent='Mac rental: {spec}, {term}', renew='Mac renewal: {spec}, {term}',
               code='Discount code {code}', member='Member discount', ai='AI subscription: {name}, {term}', guard=', with account guarantee',
               ai_member='Member discount on AI subscriptions', topup='Account balance top-up', total='Total paid', method='Payment method',
               cny='Charged {cny} at {rate} CNY per USD', refunded='Refunded', net='Net after refunds', usd='Amounts in US dollars.',
               print='Print or save as PDF', legal='', email='Email',
               m={'alipay': 'Alipay', 'usdt': 'USDT (crypto)', 'balance': 'Account balance', 'manual': 'Paid offline', 'wxpay': 'WeChat Pay'},
               months={1: '1 month', 3: '3 months', 6: '6 months', 12: '12 months'}, mo='{n} months'),
    'ja': dict(title='領収書', no='領収書番号', issued='発行日', paid='お支払い日時', seller='発行者', buyer='宛先', tax='登録番号', order='注文番号',
               item='内容', amount='金額', rent='Mac レンタル：{spec}（{term}）', renew='Mac 利用期間の更新：{spec}（{term}）',
               code='割引コード {code}', member='会員割引', ai='AI サブスクリプション：{name}（{term}）', guard='、アカウント停止補償つき',
               ai_member='AI サブスクリプションの会員割引', topup='アカウント残高へのチャージ', total='お支払い金額', method='お支払い方法',
               cny='レート {rate} で {cny} をお支払い', refunded='返金済み', net='返金後のお支払い額', usd='金額は米ドル表示です。',
               print='印刷または PDF で保存', legal='', email='メールアドレス',
               m={'alipay': 'Alipay', 'usdt': 'USDT（暗号資産）', 'balance': 'アカウント残高', 'manual': 'サイト外でのお支払い', 'wxpay': 'WeChat Pay'},
               months={1: '1 か月', 3: '3 か月', 6: '6 か月', 12: '12 か月'}, mo='{n} か月'),
    'ko': dict(title='영수증', no='영수증 번호', issued='발행일', paid='결제 일시', seller='발행자', buyer='청구 대상', tax='사업자등록번호', order='주문 번호',
               item='항목', amount='금액', rent='Mac 대여: {spec}, {term}', renew='Mac 연장: {spec}, {term}',
               code='할인 코드 {code}', member='회원 할인', ai='AI 구독: {name}, {term}', guard=', 계정 정지 보상 포함',
               ai_member='AI 구독 회원 할인', topup='계정 잔액 충전', total='결제 금액', method='결제 수단',
               cny='환율 {rate} 기준 {cny} 결제', refunded='환불됨', net='환불 후 결제 금액', usd='금액은 미국 달러 기준입니다.',
               print='인쇄 또는 PDF로 저장', legal='', email='이메일',
               m={'alipay': 'Alipay', 'usdt': 'USDT(암호화폐)', 'balance': '계정 잔액', 'manual': '사이트 외 결제', 'wxpay': 'WeChat Pay'},
               months={1: '1개월', 3: '3개월', 6: '6개월', 12: '12개월'}, mo='{n}개월'),
    'es': dict(title='Recibo', no='N.º de recibo', issued='Fecha de emisión', paid='Fecha de pago', seller='Emisor', buyer='Cliente',
               tax='NIF / identificación fiscal', order='N.º de pedido', item='Concepto', amount='Importe', rent='Alquiler de Mac: {spec}, {term}',
               renew='Renovación de Mac: {spec}, {term}', code='Código de descuento {code}', member='Descuento de cliente',
               ai='Suscripción de IA: {name}, {term}', guard=', con garantía contra bloqueos', ai_member='Descuento de cliente en suscripciones de IA',
               topup='Recarga de saldo', total='Total pagado', method='Forma de pago', cny='Cobrado {cny} a {rate} CNY por USD',
               refunded='Reembolsado', net='Neto tras reembolsos', usd='Importes en dólares estadounidenses.', print='Imprimir o guardar como PDF',
               legal='', email='Correo electrónico',
               m={'alipay': 'Alipay', 'usdt': 'USDT (cripto)', 'balance': 'Saldo de la cuenta', 'manual': 'Pago por otros medios', 'wxpay': 'WeChat Pay'},
               months={1: '1 mes', 3: '3 meses', 6: '6 meses', 12: '12 meses'}, mo='{n} meses'),
    'pt': dict(title='Recibo', no='Nº do recibo', issued='Data de emissão', paid='Pago em', seller='Emitente', buyer='Cliente',
               tax='CPF / CNPJ / identificação fiscal', order='Nº do pedido', item='Descrição', amount='Valor', rent='Aluguel de Mac: {spec}, {term}',
               renew='Renovação de Mac: {spec}, {term}', code='Cupom {code}', member='Desconto de cliente', ai='Assinatura de IA: {name}, {term}',
               guard=', com garantia contra suspensão', ai_member='Desconto de cliente nas assinaturas de IA', topup='Recarga de saldo',
               total='Total pago', method='Forma de pagamento', cny='Cobrado {cny} a {rate} CNY por USD', refunded='Reembolsado',
               net='Líquido após reembolsos', usd='Valores em dólares americanos.', print='Imprimir ou salvar como PDF', legal='', email='E-mail',
               m={'alipay': 'Alipay', 'usdt': 'USDT (cripto)', 'balance': 'Saldo da conta', 'manual': 'Pagamento por outros meios', 'wxpay': 'WeChat Pay'},
               months={1: '1 mês', 3: '3 meses', 6: '6 meses', 12: '12 meses'}, mo='{n} meses'),
    'fr': dict(title='Reçu', no='N° de reçu', issued='Date d’émission', paid='Payé le', seller='Émetteur', buyer='Client',
               tax='N° d’identification fiscale', order='N° de commande', item='Désignation', amount='Montant', rent='Location de Mac : {spec}, {term}',
               renew='Renouvellement de Mac : {spec}, {term}', code='Code promo {code}', member='Remise client', ai='Abonnement IA : {name}, {term}',
               guard=', avec garantie contre la suspension', ai_member='Remise client sur les abonnements IA', topup='Rechargement du solde',
               total='Total payé', method='Moyen de paiement', cny='{cny} débités au taux de {rate} CNY pour 1 USD', refunded='Remboursé',
               net='Net après remboursements', usd='Montants en dollars américains.', print='Imprimer ou enregistrer en PDF', legal='', email='E-mail',
               m={'alipay': 'Alipay', 'usdt': 'USDT (crypto)', 'balance': 'Solde du compte', 'manual': 'Paiement hors site', 'wxpay': 'WeChat Pay'},
               months={1: '1 mois', 3: '3 mois', 6: '6 mois', 12: '12 mois'}, mo='{n} mois'),
    'de': dict(title='Quittung', no='Quittungsnummer', issued='Ausstellungsdatum', paid='Bezahlt am', seller='Aussteller', buyer='Kunde',
               tax='Steuernummer / USt-IdNr.', order='Bestellnummer', item='Beschreibung', amount='Betrag', rent='Mac-Miete: {spec}, {term}',
               renew='Mac-Verlängerung: {spec}, {term}', code='Rabattcode {code}', member='Kundenrabatt', ai='KI-Abo: {name}, {term}',
               guard=', mit Garantie bei Kontosperre', ai_member='Kundenrabatt auf KI-Abos', topup='Guthabenaufladung', total='Gezahlter Betrag',
               method='Zahlungsart', cny='{cny} zum Kurs von {rate} CNY je USD abgebucht', refunded='Erstattet', net='Netto nach Erstattungen',
               usd='Beträge in US-Dollar.', print='Drucken oder als PDF speichern', legal='', email='E-Mail',
               m={'alipay': 'Alipay', 'usdt': 'USDT (Krypto)', 'balance': 'Guthaben', 'manual': 'Außerhalb der Website bezahlt', 'wxpay': 'WeChat Pay'},
               months={1: '1 Monat', 3: '3 Monate', 6: '6 Monate', 12: '12 Monate'}, mo='{n} Monate'),
    'ru': dict(title='Квитанция', no='Номер квитанции', issued='Дата выдачи', paid='Дата оплаты', seller='Получатель платежа', buyer='Плательщик',
               tax='ИНН / налоговый номер', order='Номер заказа', item='Описание', amount='Сумма', rent='Аренда Mac: {spec}, {term}',
               renew='Продление аренды Mac: {spec}, {term}', code='Промокод {code}', member='Персональная скидка', ai='Подписка на ИИ: {name}, {term}',
               guard=', с гарантией от блокировки', ai_member='Персональная скидка на подписки на ИИ', topup='Пополнение баланса',
               total='Итого оплачено', method='Способ оплаты', cny='Списано {cny} по курсу {rate} CNY за 1 USD', refunded='Возвращено',
               net='Итого с учётом возвратов', usd='Суммы указаны в долларах США.', print='Распечатать или сохранить в PDF', legal='',
               email='Эл. почта',
               m={'alipay': 'Alipay', 'usdt': 'USDT (криптовалюта)', 'balance': 'Баланс аккаунта', 'manual': 'Оплата вне сайта', 'wxpay': 'WeChat Pay'},
               months={1: '1 месяц', 3: '3 месяца', 6: '6 месяцев', 12: '12 месяцев'}, mo='{n} мес.'),
}


def colon(lang):
    return {'zh-CN': '：', 'zh-TW': '：', 'ja': '：', 'fr': '\u00a0: '}.get(lang, ': ')


def term(lang, n):
    t = S[lang]
    return t['months'].get(n) or t['mo'].format(n=n)


# ---------- numbering and issuing ----------

def next_no(db: DB, year):
    """The next receipt number of `year`, without gaps: a counter row locked until the transaction ends."""
    key = 'receipt_seq_%d' % year
    if db.bind.dialect.name == 'postgresql':
        db.execute(pg_insert(Setting).values(key=key, value='0').on_conflict_do_nothing(index_elements=['key']))
    elif db.get(Setting, key) is None:
        db.add(Setting(key=key, value='0'))
        db.flush()
    row = db.execute(select(Setting).where(Setting.key == key).with_for_update().execution_options(populate_existing=True)).scalar_one()
    n = int(row.value or '0') + 1
    row.value = str(n)
    db.flush()                      # the session does not autoflush: the next number in this transaction must see it
    return '%s-%d-%06d' % (PREFIX, year, n)


def seller(db: DB):
    return {k: store.get(db, 'invoice_' + k) for k in ('company', 'address', 'tax_id', 'email', 'note')}


def billing_of(u: User):
    return {'name': u.bill_name, 'company': u.bill_company, 'tax_id': u.bill_tax_id, 'address': u.bill_address, 'email': u.email}


def issue_order(db: DB, o: Order):
    """The receipt of a paid order (none for free orders). Idempotent."""
    if o.total <= 0 or not o.paid_at:
        return None
    have = db.execute(select(Invoice).where(Invoice.order_id == o.id)).scalar_one_or_none()
    if have:
        return have
    inv = Invoice(no=next_no(db, now().year), kind='order', user_id=o.user_id, order_id=o.id, amount=o.total,
                  billing=billing_of(o.user), seller=seller(db), issued_at=now())
    db.add(inv)
    db.flush()
    return inv


def issue_card(db: DB, o: CardOrder):
    """The receipt of a paid card order. Idempotent."""
    if o.total <= 0 or not o.paid_at:
        return None
    have = db.execute(select(Invoice).where(Invoice.card_order_id == o.id)).scalar_one_or_none()
    if have:
        return have
    inv = Invoice(no=next_no(db, now().year), kind='card', user_id=o.user_id, card_order_id=o.id, amount=o.total,
                  billing=billing_of(o.user), seller=seller(db), issued_at=now())
    db.add(inv)
    db.flush()
    return inv


def issue_topup(db: DB, t: TopUp, u: User):
    have = db.execute(select(Invoice).where(Invoice.topup_id == t.id)).scalar_one_or_none()
    if have:
        return have
    inv = Invoice(no=next_no(db, now().year), kind='topup', user_id=t.user_id, topup_id=t.id, amount=t.amount,
                  billing=billing_of(u), seller=seller(db), issued_at=now())
    db.add(inv)
    db.flush()
    return inv


# ---------- the page ----------

PRINT_JS = "document.getElementById('p').addEventListener('click',function(){window.print()});"
PRINT_HASH = "'sha256-%s'" % base64.b64encode(hashlib.sha256(PRINT_JS.encode()).digest()).decode()
CSP = "default-src 'none'; style-src 'unsafe-inline'; script-src %s; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'" % PRINT_HASH

CSS = '''*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue","PingFang SC","Hiragino Sans","Apple SD Gothic Neo","Segoe UI",Roboto,Arial,sans-serif;color:#1d1d1f;background:#f5f5f7;font-size:14px;line-height:1.5}
.page{max-width:820px;margin:32px auto;background:#fff;border-radius:18px;padding:48px}
h1{font-size:32px;font-weight:600;letter-spacing:-.01em}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:24px;flex-wrap:wrap}
.meta{text-align:right;color:#424245}.meta b{color:#1d1d1f;font-weight:600}
.parties{display:grid;grid-template-columns:1fr 1fr;gap:32px;margin-top:36px}
.parties h2,.k{font-size:12px;font-weight:600;color:#6e6e73;text-transform:uppercase;letter-spacing:.04em}
.parties p{margin-top:6px;white-space:pre-line;overflow-wrap:anywhere}
table{width:100%;border-collapse:collapse;margin-top:36px;font-variant-numeric:tabular-nums}
th{text-align:left;font-size:12px;color:#6e6e73;font-weight:600;padding:0 0 10px;border-bottom:1px solid #d2d2d7}
td{padding:12px 0;border-bottom:1px solid #e8e8ed;vertical-align:top}
td.n,th.n{text-align:right;white-space:nowrap;padding-left:24px}
tr.total td{border-bottom:0;font-weight:600;font-size:17px;padding-top:16px}
tr.sub td{color:#6e6e73;border-bottom:0;padding-top:4px}
.foot{margin-top:32px;color:#6e6e73;font-size:12px}.foot p+p{margin-top:4px}
button{margin-top:28px;min-height:44px;padding:0 22px;border:0;border-radius:980px;background:#0071e3;color:#fff;font-size:15px;cursor:pointer}
@media print{body{background:#fff}.page{margin:0;border-radius:0;padding:0;max-width:none}button{display:none}}
@media(max-width:600px){.page{margin:0;border-radius:0;padding:28px 20px}.parties{grid-template-columns:1fr}.meta{text-align:left}}'''
# The print button sits under the last receipt; on paper every receipt starts a new sheet.
MANY_CSS = '''body>#p{display:block;margin:0 auto 40px}
@media print{.page{break-after:page}.page:last-of-type{break-after:auto}}'''


def lines(lang, inv: Invoice):
    """[(text, cents)] of the receipt, then the total."""
    t = S[lang]
    if inv.kind == 'topup':
        return [(t['topup'], inv.amount)]
    if inv.kind == 'card':                      # "Claude Pro 1 month × 2", named like the shop names it in this language
        o = inv.card_order
        return [('%s %s × %d' % (o.product_name if lang == 'zh-CN' else o.product_name_en,
                                 optlabel.label(o.sku_label, o.sku_label_en, lang), o.qty), o.total)]
    o = inv.order
    sp = mailer.spec(lang, o.model, o.chip, o.memory_gb, o.storage_gb)
    out = [(t['renew' if o.kind == 'renew' else 'rent'].format(spec=sp, term=term(lang, o.months)), o.rent)]
    if o.discount:
        out.append((t['code'].format(code=o.discount_code) if o.discount_source == 'code' and o.discount_code else t['member'], -o.discount))
    for a in o.ai or []:
        name = ('%s %s' % (a.get('brand') or '', a.get('name') or '')).strip() + (t['guard'] if a.get('guard') else '')
        out.append((t['ai'].format(name=name, term=term(lang, o.months)), ((a.get('price') or 0) + (a.get('guard_price') or 0)) * o.months))
    if o.ai_discount:
        out.append((t['ai_member'], -o.ai_discount))
    return out


def _page(inv: Invoice, lang):
    lang = mailer.lang_of(lang)
    t = S[lang]
    e = lambda s: html.escape(str(s or ''), quote=True)
    sel, buy = inv.seller or {}, inv.billing or {}
    c = colon(lang)
    seller_lines = [sel.get('company') or store_name(), sel.get('address'), (t['tax'] + c + sel['tax_id']) if sel.get('tax_id') else '',
                    sel.get('email')]
    buyer_lines = [buy.get('company'), buy.get('name'), buy.get('address'), (t['tax'] + c + buy['tax_id']) if buy.get('tax_id') else '',
                   buy.get('email')]
    if inv.kind in ('order', 'card'):
        o = inv.order if inv.kind == 'order' else inv.card_order
        paid, method, ref = o.paid_at, o.pay_method, o.no
        cny = t['cny'].format(cny=mailer.cny(lang, o.total_cny), rate=o.rate) if o.pay_method == 'alipay' and o.total_cny else ''
        refunded = o.refund_amount or 0
    else:
        tp = inv.topup
        paid, method, ref = tp.paid_at, tp.pay_method, tp.no
        cny = t['cny'].format(cny=mailer.cny(lang, tp.amount_cny), rate=tp.rate) if tp.pay_method == 'alipay' and tp.amount_cny else ''
        refunded = 0
    rows = ''.join('<tr><td>%s</td><td class="n">%s</td></tr>' % (e(txt), e(mailer.usd(lang, c) if c >= 0 else '−' + mailer.usd(lang, -c)))
                   for txt, c in lines(lang, inv))
    rows += '<tr class="total"><td>%s</td><td class="n">%s</td></tr>' % (e(t['total']), e(mailer.usd(lang, inv.amount)))
    rows += '<tr class="sub"><td>%s%s%s%s</td><td></td></tr>' % (e(t['method']), c, e(t['m'].get(method, method)), (' · ' + e(cny)) if cny else '')
    if refunded:
        rows += '<tr class="sub"><td>%s</td><td class="n">−%s</td></tr>' % (e(t['refunded']), e(mailer.usd(lang, refunded)))
        rows += '<tr class="sub"><td>%s</td><td class="n">%s</td></tr>' % (e(t['net']), e(mailer.usd(lang, inv.amount - refunded)))
    foot = [t['usd']] + ([t['legal']] if t['legal'] else []) + ([sel['note']] if sel.get('note') else [])
    hl = {'zh-CN': 'zh-Hans', 'zh-TW': 'zh-Hant'}.get(lang, lang)
    page = ('<main class="page">'
            '<div class="top"><h1>%s</h1><div class="meta"><p><span class="k">%s</span><br><b>%s</b></p><p style="margin-top:8px">%s' + c + '%s<br>%s' + c + '%s<br>%s' + c + '%s</p></div></div>'
            '<div class="parties"><div><h2>%s</h2><p>%s</p></div><div><h2>%s</h2><p>%s</p></div></div>'
            '<table><thead><tr><th>%s</th><th class="n">%s</th></tr></thead><tbody>%s</tbody></table>'
            '<div class="foot">%s</div>%%s</main>') % (
        e(t['title']), e(t['no']), e(inv.no), e(t['issued']), e(mailer.date(lang, inv.issued_at)),
        e(t['paid']), e(mailer.datetime_(lang, paid)) if paid else '—', e(t['order']), e(ref),
        e(t['seller']), '<br>'.join(e(x) for x in seller_lines if x), e(t['buyer']), '<br>'.join(e(x) for x in buyer_lines if x),
        e(t['item']), e(t['amount']), rows, ''.join('<p>%s</p>' % e(x) for x in foot))
    return hl, '%s %s' % (t['title'], inv.no), page, t['print']


def _document(hl, title, pages, button):
    return ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="robots" content="noindex"><title>%s</title><style>%s</style></head><body>%s'
            '<button type="button" id="p">%s</button><script>%s</script></body></html>') % (
        hl, html.escape(title), CSS + MANY_CSS, ''.join(pages), html.escape(button), PRINT_JS)


def render(inv: Invoice, lang):
    hl, title, page, button = _page(inv, lang)
    return _document(hl, title, [page % ''], button)


def render_many(invs, lang):
    """Several receipts in one printable document, one per sheet (the account page prints the ones a customer picks)."""
    parts = [_page(i, lang) for i in invs]
    hl, _, _, button = parts[0]
    return _document(hl, ', '.join(p[1] for p in parts[:3]) + ('…' if len(parts) > 3 else ''), [p[2] % '' for p in parts], button)


def store_name():
    return 'macyun'


def json_of(inv: Invoice):
    return {'no': inv.no, 'kind': inv.kind, 'amount': inv.amount, 'issued_at': inv.issued_at.isoformat(),
            'order_no': inv.order.no if inv.order else None, 'topup_no': inv.topup.no if inv.topup else None,
            'card_order_no': inv.card_order.no if inv.card_order else None}
