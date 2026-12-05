# API documentation for customers: /developers/ in every language. Prose is localised like every page; the code
# samples are the same everywhere. Sentences with code in them are named strings (<!--k:dev_…-->) so translators see
# the whole sentence, with <mono>…</mono> around the code.
import json, os
from .common import NAV, W, H2, LEAD, BODY, footer, page, page_head

DOMAIN = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site.config.json'),
                        encoding='utf-8'))['domain'].rstrip('/')
BASE = DOMAIN + '/api/v1'

PRE = ('margin-top: 18px; background: #1d1d1f; color: #f5f5f7; border-radius: 18px; padding: 22px 24px; overflow-x: auto; '
       "font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 14px; line-height: 1.6; white-space: pre")
H3 = 'margin-top: 40px; font-size: 24px; font-weight: 600; line-height: 1.17'
P = 'margin-top: 12px; max-width: 760px; ' + BODY
MONO = "font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 14px"
CELL = 'padding: 14px 16px 14px 0; border-top: 1px solid #d2d2d7; vertical-align: top'


def code(text):
    return '<pre tabindex="0" role="region" aria-label="@@CODE_EXAMPLE@@" style="%s"><code>%s</code></pre>' % (PRE, text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def section(sid, title, inner, grey=False):
    return '''<section id="%s" style="%spadding: 88px 0">
<div style="%s">
<h2 style="%s">%s</h2>
%s
</div>
</section>''' % (sid, 'background: #f5f5f7; ' if grey else '', W, H2, title, inner)


def table(head, rows, mono_first=True, last_tag=False):
    th = ''.join('<th scope="col" style="padding: 0 16px 12px 0; text-align: left; font-size: 12px; font-weight: 600; color: #6e6e73">%s</th>' % h for h in head)
    body = ''
    for r in rows:
        cells = []
        for i, c in enumerate(r):
            style = CELL + ('; white-space: nowrap; ' + MONO if (i == 0 and mono_first) else '; white-space: nowrap' if i == 0 else '')
            tag = ' class="dt-tag"' if (last_tag and i == len(r) - 1) else ''
            cells.append('<td%s style="%s">%s</td>' % (tag, style, c))
        body += '<tr>%s</tr>' % ''.join(cells)
    return ('<div class="dt" style="margin-top: 24px; overflow-x: auto"><table style="width: 100%%; min-width: 640px; border-collapse: collapse; '
            'font-size: 15px; line-height: 1.47">\n<thead><tr>%s</tr></thead>\n<tbody>%s</tbody>\n</table></div>') % (th, body)


ORDER_REQ = '''curl -X POST %s/orders \\
  -H "Authorization: Bearer $MACYUN_KEY" \\
  -H "Content-Type: application/json" \\
  -H "Idempotency-Key: build-2026-12-03-001" \\
  -d '{
    "sku": "mac-mini_m4_10c10g_16gb_256gb",
    "months": 1,
    "ai": [{"provider": "claude", "tier": 1, "ban_protection": false}],
    "allow_preorder": false,
    "reference": "job-1042",
    "max_total": 12990
  }\'''' % BASE

ORDER_RES = '''HTTP/1.1 201 Created

{
  "order": {
    "no": "MB20261203482913",
    "type": "new",
    "status": "delivered",
    "spec": {"sku": "mac-mini_m4_10c10g_16gb_256gb", "model": "Mac mini", "chip": "M4",
             "cpu_cores": 10, "gpu_cores": 10, "memory_gb": 16, "storage_gb": 256},
    "months": 1,
    "amounts": {"currency": "USD", "machine_monthly": 9990, "rent": 9990,
                "ai_monthly": 3000, "discount": 0, "total": 12990},
    "pay_method": "balance",
    "device_id": 128,
    "paid_at": "2026-12-03T08:14:05+00:00",
    "delivered_at": "2026-12-03T08:14:05+00:00",
    "preorder_deadline": null,
    "reference": "job-1042"
  },
  "device": {
    "id": 128,
    "status": "active",
    "starts_at": "2026-12-03T08:14:05+00:00",
    "ends_at": "2027-01-03T08:14:05+00:00",
    "connection": {
      "ip": "203.0.113.24",
      "ssh_user": "admin",
      "ssh_password": "…",
      "uu_code": "832 541 907",
      "uu_password": "…",
      "sunlogin_id": "1 284 556 790",
      "sunlogin_code": "…"
    }
  },
  "account": {"currency": "USD", "balance": 37010, "credit_limit": 0, "available": 37010,
              "debt": {"amount": 0, "since": null, "due_at": null, "overdue": false}}
}'''

ERROR_RES = '''HTTP/1.1 402 Payment Required

{
  "error": "insufficient_funds",
  "message": "Balance plus credit line is less than the order total. Nothing was charged. Add funds and try again."
}'''

PY = '''import os, uuid, requests

API = "%s"
H = {"Authorization": "Bearer " + os.environ["MACYUN_KEY"]}

stock = requests.get(API + "/catalog", params={"model": "Mac mini", "in_stock": "true"}, headers=H, timeout=30).json()
sku = stock["machines"][0]["sku"]

quote = requests.post(API + "/quote", json={"sku": sku, "months": 1}, headers=H, timeout=30).json()
total = quote["amounts"]["total"]

r = requests.post(API + "/orders", headers={**H, "Idempotency-Key": str(uuid.uuid4())},
                  json={"sku": sku, "months": 1, "max_total": total}, timeout=30)
r.raise_for_status()
device = r.json()["device"]
print(device["connection"]["ip"])''' % BASE

SHOP_REQ = '''curl %s/shop/products -H "Authorization: Bearer $MACYUN_KEY"

curl -X POST %s/shop/orders \\
  -H "Authorization: Bearer $MACYUN_KEY" \\
  -H "Content-Type: application/json" \\
  -H "Idempotency-Key: claude-2026-12-05-001" \\
  -d '{"sku_id": 12, "qty": 1, "reference": "customer-1042", "max_total": 2200}\'''' % (BASE, BASE)

SHOP_RES = '''HTTP/1.1 201 Created

{
  "shop_order": {
    "no": "CD20261205123456",
    "reference": "customer-1042",
    "status": "delivered",
    "product": {"slug": "claude-pro", "name": "Claude Pro"},
    "sku": {"id": 12, "label": "1 month"},
    "qty": 1, "price": 2200, "total": 2200, "currency": "USD",
    "pay_method": "balance",
    "paid_at": "2026-12-05T08:14:05+00:00",
    "delivered_at": "2026-12-05T08:14:05+00:00",
    "preorder_deadline": null,
    "revealed": false
  },
  "account": {"currency": "USD", "balance": 47800, "credit_limit": 0, "available": 47800,
              "debt": {"amount": 0, "since": null, "due_at": null, "overdue": false}}
}'''

REVEAL = '''curl -X POST %s/shop/orders/CD20261205123456/reveal \\
  -H "Authorization: Bearer $MACYUN_KEY"

{"no": "CD20261205123456", "items": ["XXXX-XXXX-XXXX"]}''' % BASE

HOOK_BODY = '''POST /your/webhook HTTP/1.1
Content-Type: application/json
Macyun-Event: device.ready
Macyun-Delivery: evt_6f1c2a4e8b0d4d6e9a512b7f
Macyun-Signature: t=1796458449,v1=5c0e…

{"id": "evt_6f1c2a4e8b0d4d6e9a512b7f", "type": "device.ready",
 "created_at": "2026-12-05T08:14:09+00:00", "data": {"device": {"id": 128, "status": "active", …}}}'''

VERIFY = '''import hashlib, hmac, time

def verify(secret: str, header: str, body: bytes) -> bool:
    parts = dict(p.split("=", 1) for p in header.split(","))
    expected = hmac.new(secret.encode(), parts["t"].encode() + b"." + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, parts.get("v1", "")) and abs(time.time() - int(parts["t"])) < 300'''

EVENTS = ['order.paid', 'device.ready', 'device.renewed', 'device.expiring', 'device.expired', 'device.released',
          'device.reset', 'order.refunded', 'shop_order.delivered']


def developers():
    start = '''<ol style="margin-top: 36px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(230px, 100%%), 1fr)); gap: 20px">
%s
</ol>''' % '\n'.join('''<li style="background: #fff; border-radius: 18px; padding: 28px; box-sizing: border-box">
<p style="font-size: 14px; font-weight: 600; color: #6e6e73">%s</p>
<h3 style="margin-top: 8px; font-size: 21px; font-weight: 600; line-height: 1.19">%s</h3>
<p style="margin-top: 8px; %s">%s</p>
</li>''' % (n, t, BODY, d) for n, t, d in [
        ('第 1 步', '申请 API 权限', '登录后在「我的设备」的 API 页面提交申请，写清楚用途。我们审核后会发邮件通知你。'),
        ('第 2 步', '创建密钥', '审核通过后，在同一个页面创建密钥。只读密钥用来查询，交易密钥用来下单和续费。'),
        ('第 3 步', '准备余额', '在「余额」页面充值。长期合作的客户可以联系我们开通欠费额度，先开机后付款。'),
        ('第 4 步', '调用接口', '程序在每个请求里带上密钥。下单成功后，有现货的机器会立即开通。'),
    ])
    auth = '''<p style="%s"><!--k:dev_auth--></p>
%s
<ul style="margin-top: 20px; max-width: 760px; padding-left: 20px; display: flex; flex-direction: column; gap: 8px; %s">
<li>密钥只在创建时显示一次。我们只保存它的指纹，客服也看不到你的密钥。</li>
<li>只读密钥能查询账户、配置、订单和设备，但看不到机器密码和兑换码；交易密钥还能下单、续费，并读取连接信息和兑换码。</li>
<li>可以给每个密钥设置 IP 白名单，只允许你的服务器使用。</li>
<li>密钥泄露时，立即在 API 页面吊销，再创建一个新的。</li>
<li>API 只接受密钥，不接受网页登录状态。请只在服务器上调用，不要把密钥放进网页或手机应用。</li>
</ul>''' % (P, code('curl %s/account \\\n  -H "Authorization: Bearer mcy_live_…"' % BASE), BODY)
    conv = table(['约定', '说明'], [
        ('地址', '<!--k:dev_base-->'),
        ('格式', '<!--k:dev_json-->'),
        ('金额', '<!--k:dev_money-->'),
        ('时间', '<!--k:dev_time-->'),
        ('分页', '<!--k:dev_page-->'),
        ('限流', '<!--k:dev_rate-->'),
    ], mono_first=False)
    billing = '''<ul style="margin-top: 24px; max-width: 760px; padding-left: 20px; display: flex; flex-direction: column; gap: 10px; %s">
<li>下单和续费都从账户余额扣款，扣款和开通在同一步完成。</li>
<li><!--k:dev_funds--></li>
<li>有欠费额度的账户，余额可以扣到负数，最低到负的额度。欠费需要在账户页显示的期限内充值补齐。</li>
<li><!--k:dev_overdue--></li>
<li>没有现货时默认不下单、不扣款。<!--k:dev_preorder--></li>
</ul>''' % BODY
    idem = '<p style="%s"><!--k:dev_idem--></p>' % P
    ai = '''<p style="%s"><!--k:dev_ai_lead--></p>
<div style="margin-top: 28px; display: flex; flex-wrap: wrap; gap: 12px">
<a href="%s/llms.txt" style="display: inline-flex; align-items: center; min-height: 44px; padding: 0 22px; border-radius: 980px; background: #0071e3; color: #fff; font-size: 17px; text-decoration: none"><!--k:dev_ai_guide--></a>
<a href="%s/openapi.json" style="display: inline-flex; align-items: center; min-height: 44px; padding: 0 22px; border-radius: 980px; border: 1px solid #0071e3; color: #0066cc; font-size: 17px; text-decoration: none"><!--k:dev_ai_spec--></a>
</div>
<p style="margin-top: 36px; max-width: 760px; font-size: 17px; font-weight: 600"><!--k:dev_ai_prompt_label--></p>
<div style="margin-top: 12px; max-width: 760px; background: #fff; border: 1px solid #d2d2d7; border-radius: 18px; padding: 20px 24px; font-size: 16px; line-height: 1.6; color: #1d1d1f; user-select: all; -webkit-user-select: all; overflow-wrap: anywhere"><!--k:dev_ai_prompt--></div>
<p style="%s"><!--k:dev_ai_note--></p>''' % (P, BASE, BASE, P)
    ep = table(['方法和路径', '说明', '密钥'], last_tag=True, rows=[
        ('GET /account', '余额、欠费额度和欠费状态', '只读'),
        ('GET /catalog', '可以下单的配置、月租、现货数量、长租折扣和 AI 订阅', '只读'),
        ('POST /quote', '计算一个配置的价格，不下单', '只读'),
        ('POST /orders', '下单开通，从余额扣款', '交易'),
        ('GET /orders', '订单列表', '只读'),
        ('GET /orders/{no}', '一个订单和它的设备', '只读'),
        ('GET /devices', '设备列表，包括预定中和已到期的', '只读'),
        ('GET /devices/{id}', '一台设备', '只读'),
        ('POST /devices/{id}/renew', '续费，从当前到期日顺延', '交易'),
        ('POST /devices/{id}/reboot', '重启这台 Mac', '交易'),
        ('POST /devices/{id}/reset', '重置：删除用户账户和里面的全部文件，换一个新账户和新密码', '交易'),
        ('GET /shop/products', '商店商品：Claude 代开和成品号的规格、价格和库存', '只读'),
        ('POST /shop/orders', '购买商店商品，从余额扣款', '交易'),
        ('GET /shop/orders', '商店订单列表', '只读'),
        ('GET /shop/orders/{no}', '一个商店订单', '只读'),
        ('POST /shop/orders/{no}/reveal', '读取兑换码或账号信息', '交易'),
        ('GET /transactions', '余额明细：充值、扣款、退款和调整', '只读'),
        ('GET /webhooks', '你的 Webhook 地址', '只读'),
        ('POST /webhooks', '添加 Webhook 地址，响应里有签名密钥（只显示这一次）', '交易'),
        ('DELETE /webhooks/{id}', '删除一个 Webhook 地址', '交易'),
        ('POST /webhooks/{id}/test', '给这个地址发一个测试事件', '交易'),
        ('GET /webhooks/{id}/deliveries', '这个地址最近 50 次推送记录', '只读'),
        ('POST /webhooks/{id}/deliveries/{event_id}/replay', '把一次推送重新发送一遍', '交易'),
    ])
    order_ex = '''<h3 style="%s">下单开通一台 Mac mini</h3>
<p style="%s"><!--k:dev_order_body--></p>
%s
<p style="%s">有现货时立即开通，响应里就有连接信息：</p>
%s
<h3 style="%s">用 Python 调用</h3>
%s''' % (H3, P, code(ORDER_REQ), P, code(ORDER_RES), H3, code(PY))
    fields = table(['字段', '说明'], [
        ('sku', '<!--k:dev_f_sku-->'),
        ('months', '<!--k:dev_f_months-->'),
        ('ai', '<!--k:dev_f_ai-->'),
        ('discount_code', '折扣码，选填。和网站上一样，只抵扣机器租金。'),
        ('max_total', '<!--k:dev_f_max-->'),
        ('allow_preorder', '<!--k:dev_f_pre-->'),
        ('reference', '<!--k:dev_f_ref-->'),
        ('dry_run', '<!--k:dev_f_dry-->'),
        ('note', '给我们的备注，选填，最多 1000 字。'),
    ])
    errors = table(['HTTP', '错误码', '含义'], [
        ('400', '<span style="%s">bad_request · missing_idempotency_key · bad_idempotency_key · bad_reference · bad_sku · bad_term · bad_ai</span>' % MONO, '<!--k:dev_err_400-->'),
        ('400', '<span style="%s">missing_max_total</span>' % MONO, '真实下单、购买或续费时没有带 max_total。'),
        ('400', '<span style="%s">bad_quantity · bad_pay_method</span>' % MONO, '商店订单的数量超出范围，或者这个商品不能用余额支付。'),
        ('400', '<span style="%s">discount_…</span>' % MONO, '<!--k:dev_err_discount-->'),
        ('401', '<span style="%s">missing_key · invalid_key</span>' % MONO, '没有带密钥，或者密钥不存在、已吊销。'),
        ('402', '<span style="%s">insufficient_funds</span>' % MONO, '余额和可用额度不够，没有扣款。'),
        ('402', '<span style="%s">account_overdue</span>' % MONO, '欠费已逾期，补齐之前不能下单或续费。'),
        ('403', '<span style="%s">insufficient_scope</span>' % MONO, '只读密钥不能下单或续费。'),
        ('403', '<span style="%s">ip_not_allowed · api_suspended · api_not_approved · account_disabled</span>' % MONO, 'IP 不在白名单里，或者账户的 API 权限没有开通、已停用。'),
        ('404', '<span style="%s">not_found</span>' % MONO, '订单或设备不存在，或者不属于你的账户。'),
        ('404', '<span style="%s">not_for_sale</span>' % MONO, '这个商店规格不存在，或者已经下架。'),
        ('405', '<span style="%s">method_not_allowed</span>' % MONO, '<!--k:dev_err_405-->'),
        ('409', '<span style="%s">out_of_stock · idempotency_conflict · cannot_renew</span>' % MONO, '没有现货；同一个幂等键用在了不同的请求上；这台设备不能续费。'),
        ('409', '<span style="%s">price_changed</span>' % MONO, '现在的总价高于 max_total，没有扣款。重新报价、确认后再试。'),
        ('409', '<span style="%s">not_delivered</span>' % MONO, '商店订单还没发货，暂时不能读取兑换码。'),
        ('409', '<span style="%s">inactive · locked · machine_offline · no_agent · agent_old · job_running</span>' % MONO, '现在不能重启或重置：设备没有在使用、租期已结束、机器联系不上、不支持，或者上一次还没完成。'),
        ('400', '<span style="%s">confirm_required · webhook_…</span>' % MONO, '重置时没有带 {"confirm": "erase"}；或者 Webhook 地址不能用（必须是公网的 https 地址，最多 5 个）。'),
        ('429', '<span style="%s">rate_limited</span>' % MONO, '请求太频繁，按 Retry-After 头等待后再试。'),
        ('429', '<span style="%s">too_many_unpaid</span>' % MONO, '<!--k:dev_err_unpaid-->'),
        ('429', '<span style="%s">over_limit</span>' % MONO, '超过了这个商品每个账户每天的购买上限。'),
        ('500', '<span style="%s">server_error</span>' % MONO, '<!--k:dev_err_500-->'),
    ], mono_first=False)
    err_intro = '<p style="%s"><!--k:dev_errors--></p>\n%s' % (P, code(ERROR_RES))
    shop = '''<p style="%s"><!--k:dev_shop_body--></p>
%s
<p style="%s"><!--k:dev_shop_res--></p>
%s
<p style="%s"><!--k:dev_shop_reveal--></p>
%s
<h3 style="%s">请求字段</h3>
%s''' % (P, code(SHOP_REQ), P, code(SHOP_RES), P, code(REVEAL), H3, table(['字段', '说明'], [
        ('sku_id', '<!--k:dev_sf_sku-->'),
        ('qty', '<!--k:dev_sf_qty-->'),
        ('allow_preorder', '<!--k:dev_sf_pre-->'),
        ('reference', '<!--k:dev_sf_ref-->'),
        ('dry_run', '<!--k:dev_sf_dry-->'),
        ('max_total', '<!--k:dev_f_max-->'),
    ]))
    hooks = '''<p style="%s"><!--k:dev_hook_body--></p>
%s
%s
<h3 style="%s">校验签名</h3>
<p style="%s"><!--k:dev_hook_sig--></p>
%s
<p style="%s"><!--k:dev_hook_retry--></p>''' % (P, code(HOOK_BODY), table(['事件', '什么时候推送'], [
        (e, '<!--k:acct.ev_%s-->' % e.replace('.', '_')) for e in EVENTS] + [('ping', '测试推送：在网站上点「发送测试」，或者调用测试接口时发出。')]),
        H3, P, code(VERIFY), P)
    body = '\n\n'.join([
        NAV,
        page_head('开发者', 'MacYun API。', '用程序查询配置和库存、从账户余额下单开通 Mac、续费并读取连接信息，也能购买 Claude 代开和成品号。适合 CI 流水线、批量开通和自动化运维。'),
        section('start', '开始使用。', start, grey=True),
        section('ai', '<!--k:dev_ai_title-->', ai),
        section('auth', '认证。', auth, grey=True),
        section('conventions', '约定。', conv),
        section('billing', '扣款与欠费。', billing, grey=True),
        section('idempotency', '安全重试。', idem),
        section('endpoints', '接口。', ep, grey=True),
        section('orders', '下单开通。', order_ex + '\n<h3 style="%s">请求字段</h3>\n%s' % (H3, fields)),
        section('shop', '购买 Claude 代开和成品号。', shop, grey=True),
        section('webhooks', 'Webhook 推送。', hooks),
        section('errors', '错误。', err_intro + '\n' + errors, grey=True),
        footer('', [('技术支持', 'Support.dc.html'), ('API 文档', None)]),
    ])
    return page('API 文档', body, height=11400)
