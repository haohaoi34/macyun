import json
from . import prices
from .common import *

T17 = 'font-size: 17px; font-weight: 600; line-height: 1.24'
T12 = 'font-size: 12px; line-height: 1.33'
GH = 'font-size: 24px; font-weight: 600; line-height: 1.2'          # option-group heading
ROW = 'display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed'
CARD = 'background: #fff; border-radius: 18px; padding: 32px; box-sizing: border-box'


def row_cards(lst, count, disabled=False, h=76):
    dis = ' disabled="{{o.off}}"' if disabled else ''
    return '''<div style="margin-top: 18px; display: flex; flex-direction: column; gap: 12px">
<sc-for list="{{%s}}" as="o" hint-placeholder-count="%d">
<button type="button" aria-pressed="{{o.on}}"%s onClick="{{o.pick}}" style="width: 100%%; min-height: %dpx; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}">
<span style="display: flex; flex-direction: column; gap: 3px; min-width: 0"><span style="%s">{{o.title}}</span><sc-if value="{{o.hasSub}}" hint-placeholder-val="{{ true }}"><span style="%s; color: {{o.subInk}}">{{o.sub}}</span></sc-if></span>
<span style="flex: none; %s; white-space: nowrap; font-variant-numeric: tabular-nums">{{o.price}}</span>
</button>
</sc-for>
</div>''' % (lst, count, dis, h, T17, T12, T12)


def grid_cards(lst, count, cols=2, disabled=False, top=18, h=88):
    dis = ' disabled="{{o.off}}"' if disabled else ''
    return '''<div style="margin-top: %dpx; display: grid; grid-template-columns: repeat(%d, minmax(0, 1fr)); gap: 12px">
<sc-for list="{{%s}}" as="o" hint-placeholder-count="%d">
<button type="button" aria-pressed="{{o.on}}"%s onClick="{{o.pick}}" style="min-height: %dpx; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}">
<span style="%s">{{o.title}}</span>
<span style="%s; color: {{o.subInk}}">{{o.sub}}</span>
<span style="%s; font-variant-numeric: tabular-nums">{{o.price}}</span>
</button>
</sc-for>
</div>''' % (top, cols, lst, count, dis, h, T17, T12, T12)


def group(gid, title, hint, inner, level='h2', hint_ink='#86868b'):
    return '''<section aria-labelledby="%s">
<%s id="%s" style="%s">%s<!--k:sp--><span style="color: %s">%s</span></%s>
%s
</section>''' % (gid, level, gid, GH, title, hint_ink, hint, level, inner)


def contact_fields(prefix, memo_hint, email=True):
    mail = (field(prefix + 'email', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"', style='flex: 1 1 220px') if email
            else '<p style="flex: 1 1 100%; font-size: 14px; line-height: 1.43; color: #424245">{{notify}}</p>')
    return '<div style="margin-top: 18px; display: flex; flex-wrap: wrap; gap: 16px">\n%s\n%s\n%s\n</div>' % (
        mail, field(prefix + 'im', '微信号或 Telegram', 'text', 'placeholder="方便我们及时联系你"', style='flex: 1 1 220px'),
        textarea(prefix + 'memo', '备注 <span>（选填）</span>', memo_hint, style='flex: 1 1 100%'))


def order(start, title, height):
    guard = lambda g: '''<sc-if value="{{%(g)s.show}}" hint-placeholder-val="{{ false }}">
<button type="button" aria-pressed="{{%(g)s.on}}" onClick="{{%(g)s.pick}}" style="margin-top: 12px; width: 100%%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{%(g)s.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f">
<span style="display: flex; align-items: center; gap: 12px; min-width: 0"><span aria-hidden="true" style="flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{%(g)s.box}}; background: {{%(g)s.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1">{{%(g)s.mark}}</span><span style="display: flex; flex-direction: column; gap: 3px; min-width: 0"><span style="%(t17)s">{{%(g)s.title}}</span><span style="%(t12)s; color: #6e6e73">{{%(g)s.sub}}</span></span></span>
<span style="flex: none; %(t12)s; white-space: nowrap; font-variant-numeric: tabular-nums">{{%(g)s.price}}</span>
</button>
</sc-if>''' % {'g': g, 't17': T17, 't12': T12}
    ai_block = lambda name, lst, note, g: '''<div style="margin-top: 22px">
<h3 style="font-size: 17px; font-weight: 600; line-height: 1.24">%s <span style="font-weight: 400; color: #6e6e73">%s</span></h3>
%s
%s
</div>''' % (name, note, grid_cards(lst, 4, top=10, h=76), guard(g))
    stage = '''<div class="stick" style="flex: 999 1 440px; min-width: 0">
<div class="ph ph-stage" data-photo="configure" data-product="{{sum.product}}" data-size="1600×1400" role="img" aria-label="照片位置" style="min-height: 520px; border-radius: 28px; background: #f5f5f7; border: 1px dashed #c7c7cc; box-sizing: border-box; padding: 24px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; text-align: center">
@@IMG@@
<p style="font-size: 14px; font-weight: 600; line-height: 1.43; color: #6e6e73">{{sum.product}}</p>
<p class="ph-hint" style="@@T12@@; color: #6e6e73">实拍照片位置 · 建议 1600×1400</p>
</div>
<p style="margin-top: 24px; @@T17@@; line-height: 1.35; text-align: center; text-wrap: balance">{{sum.short}}</p>
<ul style="margin-top: 26px; padding-top: 26px; border-top: 1px solid #d2d2d7; list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; text-align: center; @@T12@@; line-height: 1.4; color: #6e6e73">
<li style="display: flex; flex-direction: column; align-items: center; gap: 10px">@@I1@@<span><span style="display: block; font-weight: 600; color: #1d1d1f">独享实体机</span>金边机房托管</span></li>
<li style="display: flex; flex-direction: column; align-items: center; gap: 10px">@@I2@@<span><span style="display: block; font-weight: 600; color: #1d1d1f">独享宽带，独立 IP</span>电费与网络全含</span></li>
<li style="display: flex; flex-direction: column; align-items: center; gap: 10px">@@I3@@<span><span style="display: block; font-weight: 600; color: #1d1d1f">自动开通</span><span style="color: {{stockInk}}">{{stockText}}</span></span></li>
</ul>
</div>'''.replace('@@IMG@@', icon('image', 30, '#6e6e73', '1.2')).replace('@@T12@@', T12).replace('@@T17@@', T17).replace('@@I1@@', icon('box', 26)).replace('@@I2@@', icon('home', 26)).replace('@@I3@@', icon('clock', 26))

    options = '\n\n'.join([
        group('g-prod', '机型。', '想租哪一款？', row_cards('products', 2)),
        group('g-chip', '芯片。', '选一款性能合适的。', row_cards('chips', 3)),
        '<sc-if value="{{hasVariants}}" hint-placeholder-val="{{ false }}">\n' + group('g-core', '处理器。', '需要多少核心？', row_cards('variants', 2)) + '\n</sc-if>',
        group('g-mem', '内存。', '需要多大的统一内存？', row_cards('mems', 3, disabled=True, h=64)),
        group('g-ssd', '存储。', '需要多大的固态硬盘？', row_cards('ssds', 4, h=64)),
        '''<section aria-labelledby="g-ai">
<h2 id="g-ai" style="%s">AI 订阅。<!--k:sp--><span style="color: #86868b">要不要一起开通？</span></h2>
<p style="margin-top: 10px; font-size: 14px; line-height: 1.43; color: #6e6e73">可选。订阅由我们直接在你的机器上开通，每家可选一档；选好档位后，还可以加购封号包赔。</p>
%s
%s
%s
</section>''' % (GH, ai_block('ChatGPT', 'aiGpt', 'OpenAI', 'gGpt'), ai_block('Claude', 'aiClaude', 'Anthropic', 'gClaude'), ai_block('Gemini', 'aiGemini', 'Google', 'gGemini')),
        group('g-term', '租期。', '租得越久，月价越低。', grid_cards('terms', 4, h=96)),
    ])

    summary = '''<aside aria-labelledby="sum-card" style="flex: 1 1 400px; min-width: 0; @@CARD@@">
<h3 id="sum-card" style="font-size: 21px; font-weight: 600; line-height: 1.19">订单摘要</h3>
<dl style="margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">机型</dt><dd style="text-align: right">{{sum.product}} · {{sum.chip}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">处理器</dt><dd style="text-align: right">{{sum.cores}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">内存</dt><dd style="text-align: right">{{sum.mem}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">存储</dt><dd style="text-align: right">{{sum.ssd}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">机房与网络</dt><dd style="text-align: right">柬埔寨金边 · 独享千兆宽带 · 独立 IP</dd></div>
<sc-if value="{{sum.hasAi}}" hint-placeholder-val="{{ false }}">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">AI 订阅</dt><dd style="text-align: right">{{sum.ai}}</dd></div>
</sc-if>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">租期</dt><dd style="text-align: right">{{sum.term}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">开通</dt><dd style="text-align: right; color: {{stockInk}}">{{sum.delivery}}</dd></div>
<div style="@@ROW@@; border-top-color: #d2d2d7; margin-top: 8px"><dt style="flex: none; color: #6e6e73">机器月租 × 月数</dt><dd style="text-align: right">{{sum.machine}} × {{sum.months}}</dd></div>
<sc-if value="{{sum.hasSave}}" hint-placeholder-val="{{ false }}">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">租期优惠</dt><dd style="text-align: right; color: #b64400">− {{sum.save}}</dd></div>
</sc-if>
<sc-if value="{{sum.hasDiscount}}" hint-placeholder-val="{{ false }}">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">{{sum.promoLabel}}</dt><dd style="text-align: right; color: #b64400">− {{sum.discount}}</dd></div>
</sc-if>
<sc-if value="{{sum.hasAi}}" hint-placeholder-val="{{ false }}">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">AI 订阅 × 月数</dt><dd style="text-align: right">{{sum.aiMonthly}} × {{sum.months}}</dd></div>
</sc-if>
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7"><dt style="font-size: 17px; font-weight: 600">应付合计</dt><dd style="font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em">{{sum.total}}</dd></div>
</dl>
<p style="margin-top: 4px; text-align: right; @@T12@@; color: #6e6e73">{{sum.payLine}}</p>
<div style="margin-top: 24px; padding-top: 20px; border-top: 1px solid #e8e8ed">
<div class="ff-row">
@@PROMO@@
<button type="button" onClick="{{applyPromo}}">{{promoBtn}}</button>
</div>
<sc-if value="{{promoOn}}" hint-placeholder-val="{{ false }}">
<p style="margin-top: 8px; @@T12@@; color: #1d7a36">{{promoApplied}} <button type="button" onClick="{{removePromo}}" style="min-height: 32px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 12px">{{promoRemove}}</button></p>
</sc-if>
<sc-if value="{{hasPromoNote}}" hint-placeholder-val="{{ false }}">
<p role="alert" style="margin-top: 8px; @@T12@@; color: #b3261e">{{promoNote}}</p>
</sc-if>
<p style="margin-top: 8px; @@T12@@; color: #6e6e73">折扣码只抵扣机器租金，不抵扣 AI 订阅和封号包赔。</p>
</div>
<div style="margin-top: 24px; display: flex; align-items: flex-start; gap: 10px">
<input id="agree" type="checkbox" onClick="{{agreed}}" style="width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3">
<label for="agree" style="font-size: 12px; line-height: 1.67; color: #424245"><!--k:agree_order--></label>
</div>
<sc-if value="{{sample}}" hint-placeholder-val="{{ true }}">
<a class="btn lg" href="Pay.dc.html" style="margin-top: 20px">提交订单并付款</a>
</sc-if>
<sc-if value="{{live}}" hint-placeholder-val="{{ false }}">
<button type="button" class="btn lg" onClick="{{submit}}" disabled="{{busy}}" style="margin-top: 20px">{{submitText}}</button>
</sc-if>
<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}">
<p role="alert" style="margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p>
</sc-if>
<p style="margin-top: 16px; font-size: 12px; line-height: 1.5; color: #6e6e73">有现货的配置付款后自动开通，连接信息立即显示在「我的设备」中；暂时没有现货的为预定，72 小时内开通，开通后会发邮件通知你。</p>
<p style="margin-top: 14px; padding-top: 14px; border-top: 1px solid #e8e8ed; font-size: 12px; line-height: 1.5; color: #6e6e73"><!--k:login_hint--></p>
</aside>'''.replace('@@CARD@@', CARD).replace('@@ROW@@', ROW).replace('@@T12@@', T12).replace(
        '@@PROMO@@', field('promo', '折扣码 <span>（选填）</span>', 'text', 'autocomplete="off" autocapitalize="characters" spellcheck="false" style="text-transform: uppercase; letter-spacing: 0.02em"', fit=True))

    body = '\n\n'.join([
        NAV,
        '''<header style="@@W@@; padding-top: 64px; display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 16px 40px">
<div>
<p style="font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73">自选配置</p>
<h1 style="margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08">租用 {{sum.product}}。</h1>
</div>
<div class="cfg-price" style="text-align: right">
<p style="font-size: 24px; font-weight: 600; line-height: 1.17; font-variant-numeric: tabular-nums">{{sum.monthly}}<span style="font-size: 14px; font-weight: 400; color: #6e6e73"> /月</span></p>
<p style="margin-top: 4px; @@T12@@; color: #6e6e73">当前配置的月费，含电费与网络</p>
</div>
</header>'''.replace('@@W@@', W).replace('@@T12@@', T12),
        '<main style="%s; padding-top: 40px; padding-bottom: 104px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px">\n\n%s\n\n<div style="flex: 1 1 400px; min-width: 0; display: flex; flex-direction: column; gap: 60px">\n\n%s\n\n</div>\n</main>' % (W, stage, options),
        '''<section id="summary" aria-labelledby="sum-h" style="background: #f5f5f7; padding: 88px 0 104px">
<div style="@@W@@">
<h2 id="sum-h" style="@@H2@@">你的 {{sum.product}}，配好了。</h2>
<p style="margin-top: 14px; max-width: 760px; @@LEAD@@; text-wrap: pretty">{{sum.line}}</p>
<div style="margin-top: 52px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px">
<div style="flex: 999 1 440px; min-width: 0; display: flex; flex-direction: column; gap: 52px">
@@CONTACT@@
@@PAY@@
</div>
@@SUMMARY@@
</div>
</div>
</section>'''.replace('@@W@@', W).replace('@@H2@@', H2).replace('@@LEAD@@', LEAD)
        .replace('@@CONTACT@@', group('g-contact', '联系方式。', '有事怎么找到你？', contact_fields('', '例如：希望预装的软件，或对系统版本的要求', email=False), 'h3', '#6e6e73'))
        .replace('@@PAY@@', group('g-pay', '支付方式。', '选一种你常用的。', grid_cards('pays', 2, h=76), 'h3', '#6e6e73'))
        .replace('@@SUMMARY@@', summary),
        '''<div class="bb" role="region" aria-label="订单摘要">
<div class="bb-in" style="@@W@@">
<p class="bb-cfg">{{sum.short}}</p>
<div class="bb-buy">
<p class="bb-price">{{sum.monthly}}<span> /月</span></p>
<a class="btn" href="#summary">继续</a>
</div>
</div>
</div>'''.replace('@@W@@', W),
        footer('可选配置与月租以本页显示为准。AI 订阅由对应的官方服务提供，使用时需遵守其用户条款。', [(start, 'MacMini.dc.html' if start == 'Mac mini' else 'MacStudio.dc.html'), ('自选配置', None)]),
    ])
    script = open(__file__.rsplit('/', 2)[0] + '/order_script.js', encoding='utf-8').read().replace("(this.props.start ?? 'Mac mini')", "(this.props.start ?? '%s')" % start) \
        .replace('/*PRICES*/null', json.dumps(prices.script_data()))
    props = ('"start":{"editor":"enum","options":["Mac mini","Mac Studio"],"default":"%s","section":"Start with"},'
             '"stock":{"editor":"enum","options":["in","pre"],"default":"in","section":"Sample stock"}' % start)
    return page(title, body, script, props, height)


def hosting_apply():
    summary = '''<aside aria-labelledby="h-sum" style="flex: 1 1 400px; min-width: 0; @@CARD@@">
<h2 id="h-sum" style="font-size: 21px; font-weight: 600; line-height: 1.19">申请摘要</h2>
<dl style="margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
<div style="@@ROW@@"><dt style="color: #6e6e73">设备</dt><dd style="text-align: right">{{sum.name}} × {{qty}}</dd></div>
<div style="@@ROW@@"><dt style="color: #6e6e73">机房</dt><dd style="text-align: right">柬埔寨金边</dd></div>
<div style="@@ROW@@"><dt style="color: #6e6e73">网络</dt><dd style="text-align: right">独享家庭宽带 · 独立 IP</dd></div>
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7"><dt style="font-size: 17px; font-weight: 600">预估月费</dt><dd style="font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em">{{sum.total}}</dd></div>
</dl>
<p style="margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73">{{sum.hint}}</p>
<div style="margin-top: 24px; display: flex; align-items: flex-start; gap: 10px">
<input id="h-agree" type="checkbox" style="width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3">
<label for="h-agree" style="font-size: 12px; line-height: 1.67; color: #424245"><!--k:agree_hosting--></label>
</div>
<sc-if value="{{sample}}" hint-placeholder-val="{{ true }}">
<a class="btn lg" href="Account.dc.html" style="margin-top: 20px">提交托管申请</a>
</sc-if>
<sc-if value="{{live}}" hint-placeholder-val="{{ false }}">
<button type="button" class="btn lg" onClick="{{submit}}" disabled="{{busy}}" style="margin-top: 20px">{{submitText}}</button>
</sc-if>
<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p></sc-if>
<sc-if value="{{done}}" hint-placeholder-val="{{ false }}"><p role="status" style="margin-top: 12px; font-size: 14px; line-height: 1.43; color: #1d7a36">{{doneText}}</p></sc-if>
<p style="margin-top: 16px; font-size: 12px; line-height: 1.5; color: #6e6e73">提交申请不会扣款。我们 [响应时间] 内联系你，确认报价和寄送地址后再付款。</p>
</aside>'''.replace('@@CARD@@', CARD.replace('#fff', '#f5f5f7')).replace('@@ROW@@', ROW.replace('#e8e8ed', '#d2d2d7'))
    device = group('f-type', '设备。', '你想托管什么？', grid_cards('types', 4, h=76) + '''
<div style="margin-top: 16px; display: flex; flex-wrap: wrap; gap: 16px">
@@MODEL@@
<div class="ff-box" role="group" aria-labelledby="h-qty-label" style="flex: 1 1 190px">
<span id="h-qty-label" class="ff-cap">数量</span>
<span aria-live="polite" class="ff-val">{{qtyText}}</span>
<span class="ff-ctl"><button type="button" aria-label="减少一台" onClick="{{minus}}">−</button><button type="button" aria-label="增加一台" onClick="{{plus}}">+</button></span>
</div>
</div>'''.replace('@@MODEL@@', field('h-model', '型号与配置', 'text', 'placeholder="例如：Mac mini M4，16GB，512GB"', style='flex: 999 1 240px')), 'h2', '#86868b')
    body = '\n\n'.join([
        NAV,
        page_head('设备托管', '申请托管。', '告诉我们你要托管什么，其余的交给我们。'),
        '<main style="%s; padding-top: 48px; padding-bottom: 104px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px">\n<div style="flex: 999 1 440px; min-width: 0; display: flex; flex-direction: column; gap: 52px">\n%s\n%s\n</div>\n%s\n</main>' % (
            W, device, group('f-contact', '联系方式。', '我们怎么找到你？', contact_fields('h-', '例如：设备功耗、需要保留的外设、预计寄出时间'), 'h2', '#86868b'), summary),
        footer('托管费以客服确认的报价为准，含宽带、IP 与电费。', [('设备托管', 'Hosting.dc.html'), ('申请托管', None)]),
    ])
    script = '''class Component extends DCLogic {
  state = { type: 0, qty: 1, busy: false, err: '', done: false };
  renderVals() {
    /*PRE:apply,acct*/
    const s = this.state || {};
    const live = !!this.props.live;
    const val = (id) => { const n = typeof document !== 'undefined' && document.getElementById(id); return n ? n.value.trim() : ''; };
    const kinds = ['Mac mini', 'Mac Studio', 'desktop', 'other'];
    // Sample colocation prices; the live site reads them from the back office. A price of 0 means a quote is needed.
    const data = [
      { name: 'Mac mini', price: @@H1@@ },
      { name: 'Mac Studio', price: @@H2@@ },
      { name: L.dev_desktop, price: @@H3@@ },
      { name: L.dev_other, price: 0 }
    ];
    const type = s.type >= 0 && s.type < data.length ? s.type : 0;
    const qty = Math.min(20, Math.max(1, s.qty || 1));
    const cur = data[type];
    return {
      qty,
      qtyText: pl(L.units, qty),
      minus: () => this.setState({ qty: Math.max(1, qty - 1) }),
      plus: () => this.setState({ qty: Math.min(20, qty + 1) }),
      types: data.map((d, i) => ({
        title: d.name,
        sub: d.price ? fmt(L.from, { p: money(d.price) }) : L.quote,
        price: '',
        on: type === i,
        ink: '#1d1d1f',
        subInk: '#6e6e73',
        ring: type === i ? '0 0 0 2px #0071e3 inset' : '0 0 0 1px #86868b inset',
        pick: () => this.setState({ type: i })
      })),
      sum: {
        name: cur.name,
        total: cur.price ? fmt(L.total_from, { p: money(cur.price * qty) }) : L.tbd,
        hint: cur.price ? L.hint : L.hint_quote
      },
      live, sample: !live, busy: !!s.busy || !!s.done, err: s.err, hasErr: !!s.err, done: !!s.done, doneText: L.sent,
      submitText: s.busy ? L.submitting : s.done ? L.sent_short : L.submit,
      submit: () => {
        const email = val('h-email');
        if (!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]{2,}$/.test(email)) { this.setState({ err: L.err_bad_email }); return; }
        const agree = document.getElementById('h-agree');
        if (!agree || !agree.checked) { this.setState({ err: L.err_agree }); return; }
        this.setState({ busy: true, err: '' });
        MacyunRT.api('POST', '/api/hosting', { device_type: kinds[type], spec: val('h-model'), quantity: qty, email, contact: val('h-im'),
                                                note: val('h-memo'), lang: L.lang }).then((r) => {
          this.setState(r.ok ? { busy: false, done: true } : { busy: false, err: L['err_' + r.data.error] || L.err_generic });
        });
      }
    };
  }
}
'''
    for k, kind in (('@@H1@@', 'Mac mini'), ('@@H2@@', 'Mac Studio'), ('@@H3@@', 'desktop')):
        script = script.replace(k, '%g' % (prices.hosting(kind) / 100))
    return page('申请托管', body, script, height=1180)


def pay():
    """Order status page: /orders/?no=MB... on the live site; sample statuses on the canvas."""
    dd = lambda label, val: '<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">%s</dt><dd style="text-align: right">%s</dd></div>' % (label, val)
    body = '\n\n'.join([
        NAV,
        '''<header style="@@W@@; padding-top: 64px">
<p style="font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73">{{eyebrow}}</p>
<h1 style="margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08">{{title}}</h1>
<p style="margin-top: 14px; max-width: 720px; @@LEAD@@">{{sub}}</p>
</header>'''.replace('@@W@@', W).replace('@@LEAD@@', LEAD),
        '''<main style="@@W@@; padding-top: 48px; padding-bottom: 104px">
<sc-if value="{{ready}}" hint-placeholder-val="{{ true }}">
<div style="display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px">
<div style="flex: 999 1 440px; min-width: 0">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.2">订单进度</h2>
<ol style="margin-top: 20px; list-style: none">
<sc-for list="{{steps}}" as="st" hint-placeholder-count="4">
<li style="display: flex; gap: 18px; padding: 18px 0; border-top: 1px solid #d2d2d7">
<span aria-hidden="true" style="flex: none; width: 28px; height: 28px; border-radius: 50%; box-sizing: border-box; border: 2px solid {{st.bar}}; background: {{st.fill}}; color: #fff; font-size: 14px; font-weight: 600; display: flex; align-items: center; justify-content: center">{{st.mark}}</span>
<div>
<p style="font-size: 17px; font-weight: 600; line-height: 1.24; color: {{st.ink}}">{{st.name}}</p>
<p style="margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{st.state}}</p>
</div>
</li>
</sc-for>
</ol>
<div style="margin-top: 32px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 28px">
<sc-if value="{{showDevices}}" hint-placeholder-val="{{ true }}"><a class="btn" href="Account.dc.html">查看我的设备</a></sc-if>
<sc-if value="{{showPay}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{payNow}}" disabled="{{busy}}">{{payText}}</button></sc-if>
<sc-if value="{{showDev}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn2" onClick="{{devPay}}" disabled="{{busy}}">{{devText}}</button></sc-if>
<sc-if value="{{showCancel}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{cancel}}" disabled="{{busy}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{cancelText}}</button></sc-if>
<sc-if value="{{showReorder}}" hint-placeholder-val="{{ false }}"><a class="btn" href="Order.dc.html">重新下单</a></sc-if>
<a href="Support.dc.html" style="font-size: 17px; display: inline-flex; align-items: center; min-height: 44px">联系客服 ›</a>
</div>
<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p></sc-if>
<p style="margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{foot}}</p>
</div>
<aside aria-labelledby="od" style="flex: 1 1 400px; min-width: 0; @@CARD@@">
<h2 id="od" style="font-size: 21px; font-weight: 600; line-height: 1.19">订单详情</h2>
<dl style="margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
@@D1@@
@@D2@@
@@D3@@
@@D4@@
@@D5@@
<sc-if value="{{d.hasAi}}" hint-placeholder-val="{{ false }}">
@@D6@@
</sc-if>
@@D7@@
<sc-if value="{{d.hasDiscount}}" hint-placeholder-val="{{ false }}">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">{{d.promoLabel}}</dt><dd style="text-align: right; color: #b64400">− {{d.discount}}</dd></div>
</sc-if>
@@D8@@
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7"><dt style="font-size: 17px; font-weight: 600">{{amountLabel}}</dt><dd style="font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em">{{d.total}}</dd></div>
</dl>
<p style="margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73">{{d.cny}}</p>
</aside>
</div>
</sc-if>
<sc-if value="{{waiting}}" hint-placeholder-val="{{ false }}">
<p role="status" style="font-size: 17px; line-height: 1.47; color: #6e6e73">{{wait}}</p>
</sc-if>
</main>'''.replace('@@W@@', W).replace('@@CARD@@', CARD.replace('#fff', '#f5f5f7'))
        .replace('@@D1@@', dd('机型', '{{d.product}}')).replace('@@D2@@', dd('处理器', '{{d.cores}}')).replace('@@D3@@', dd('内存', '{{d.mem}}'))
        .replace('@@D4@@', dd('存储', '{{d.ssd}}')).replace('@@D5@@', dd('机房与网络', '柬埔寨金边 · 独享千兆宽带 · 独立 IP')).replace('@@D6@@', dd('AI 订阅', '{{d.ai}}'))
        .replace('@@D7@@', dd('租期', '{{d.term}}')).replace('@@D8@@', dd('支付方式', '{{d.pay}}'))
        .replace('@@ROW@@', ROW.replace('#e8e8ed', '#d2d2d7')),
        footer('', [('我的设备', 'Account.dc.html'), ('订单详情', None)]),
    ])
    script = open(__file__.rsplit('/', 2)[0] + '/pay_script.js', encoding='utf-8').read().replace('/*PRICES*/null', json.dumps(prices.script_data()))
    props = '"status":{"editor":"enum","options":["delivered","preorder","unpaid","cancelled"],"default":"delivered","section":"Order status"}'
    return page('订单详情', body, script, props, 1100)


def account():
    """My Devices: rentals with their remote-access details (SSH, UU 远程, 向日葵), AI subscriptions, renewals, orders, password."""
    mono = "font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
    line = 'display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed'
    link = 'font-size: 17px; display: inline-flex; align-items: center; min-height: 44px'
    panel = 'background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box'
    small_btn = 'min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px'
    choice = 'min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{%s.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f'
    devices = '''<div style="margin-top: 32px; display: flex; flex-direction: column; gap: 20px">
<sc-if value="{{noDevices}}" hint-placeholder-val="{{ false }}">
<div style="@@PANEL@@">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">你还没有租用设备。</h2>
<p style="margin-top: 8px; font-size: 17px; line-height: 1.47; color: #424245">选好配置并付款，有现货的机器会立即开通，连接信息就显示在这里。</p>
<div style="margin-top: 16px; display: flex; flex-wrap: wrap; gap: 12px"><a class="btn" href="Order.dc.html">选配 Mac mini</a><a class="btn2" href="OrderStudio.dc.html">选配 Mac Studio</a></div>
</div>
</sc-if>
<sc-for list="{{devices}}" as="d" hint-placeholder-count="2">
<article style="@@PANEL@@">
<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px">
<div style="display: flex; align-items: center; gap: 18px">
@@THUMB@@
<div>
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">{{d.name}}</h2>
<p style="margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{d.spec}}</p>
</div>
</div>
<span style="display: inline-flex; align-items: center; gap: 8px; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{d.pillBg}}; color: {{d.pillInk}}; font-size: 13px; font-weight: 600"><span aria-hidden="true" style="width: 8px; height: 8px; border-radius: 50%; box-sizing: border-box; {{d.pillDot}}"></span>{{d.pillText}}</span>
</div>
<sc-if value="{{d.active}}" hint-placeholder-val="{{ true }}">
<div style="margin-top: 24px; background: #fff; border-radius: 12px; padding: 8px 24px">
<h3 style="padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43">连接信息 <span style="font-weight: 400; color: #6e6e73">· SSH、UU 远程、向日葵</span></h3>
<dl style="font-size: 14px; line-height: 1.43">
<sc-for list="{{d.rows}}" as="r" hint-placeholder-count="8">
<div style="@@LINE@@"><dt style="color: #6e6e73">{{r.label}}</dt><dd style="display: flex; align-items: center; gap: 12px; min-width: 0"><span style="@@MONO@@; overflow-wrap: anywhere">{{r.value}}</span><sc-if value="{{r.secret}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{r.toggle}}" style="@@SMALL@@">{{r.toggleText}}</button></sc-if><button type="button" onClick="{{r.copy}}" style="@@SMALL@@">{{r.copyText}}</button></dd></div>
</sc-for>
</dl>
</div>
</sc-if>
<sc-if value="{{d.hasAi}}" hint-placeholder-val="{{ true }}">
<div style="margin-top: 16px; background: #fff; border-radius: 12px; padding: 8px 24px">
<h3 style="padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43">AI 订阅 <span style="font-weight: 400; color: #6e6e73">· 由我们在这台机器上开通</span></h3>
<dl style="font-size: 14px; line-height: 1.43">
<sc-for list="{{d.ai}}" as="a" hint-placeholder-count="2">
<div style="@@LINE@@"><dt>{{a.name}}</dt><dd style="color: {{a.ink}}; font-weight: 600">{{a.status}}</dd></div>
</sc-for>
</dl>
</div>
</sc-if>
<sc-if value="{{d.hasNote}}" hint-placeholder-val="{{ false }}">
<p style="margin-top: 20px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">{{d.note}}</p>
</sc-if>
<div style="margin-top: 20px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 28px">
<p style="font-size: 14px; line-height: 1.43; color: #6e6e73">{{d.dates}}</p>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 28px">
<a href="Support.dc.html" style="@@LINK@@">连接指南 ›</a>
<sc-if value="{{d.canReport}}" hint-placeholder-val="{{ true }}"><button type="button" onClick="{{d.report}}" style="@@LINK@@; padding: 0; background: none; border: 0; color: #0066cc">报修 ›</button></sc-if>
<sc-if value="{{d.pending}}" hint-placeholder-val="{{ false }}"><a href="{{d.orderHref}}" style="@@LINK@@">查看进度 ›</a></sc-if>
<sc-if value="{{d.canRenew}}" hint-placeholder-val="{{ true }}"><button type="button" class="btn" onClick="{{d.toggleRenew}}">{{d.renewBtn}}</button></sc-if>
</div>
</div>
<sc-if value="{{d.renewOpen}}" hint-placeholder-val="{{ false }}">
<div style="margin-top: 20px; background: #fff; border-radius: 12px; padding: 24px">
<h3 style="font-size: 17px; font-weight: 600; line-height: 1.24">续费 {{d.name}}</h3>
<div style="margin-top: 14px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px">
<sc-for list="{{d.terms}}" as="t" hint-placeholder-count="4">
<button type="button" aria-pressed="{{t.on}}" onClick="{{t.pick}}" style="@@CHOICE_T@@"><span style="font-size: 17px; font-weight: 600">{{t.title}}</span><span style="font-size: 12px; color: #6e6e73">{{t.sub}}</span></button>
</sc-for>
</div>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px">
<sc-for list="{{d.pays}}" as="p" hint-placeholder-count="2">
<button type="button" aria-pressed="{{p.on}}" onClick="{{p.pick}}" style="@@CHOICE_P@@"><span style="font-size: 17px; font-weight: 600">{{p.title}}</span></button>
</sc-for>
</div>
<div style="margin-top: 16px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px">
<button type="button" class="btn" onClick="{{d.renewGo}}" disabled="{{d.renewBusy}}">{{d.renewGoText}}</button>
<span style="font-size: 12px; line-height: 1.5; color: #6e6e73">{{d.renewNote}}</span>
</div>
<sc-if value="{{d.hasRenewErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin-top: 10px; font-size: 14px; color: #b3261e">{{d.renewErr}}</p></sc-if>
</div>
</sc-if>
</article>
</sc-for>
</div>'''.replace('@@PANEL@@', panel).replace('@@LINE@@', line).replace('@@MONO@@', mono).replace('@@LINK@@', link).replace('@@SMALL@@', small_btn) \
        .replace('@@THUMB@@', thumb('box', 'white')).replace('@@CHOICE_T@@', choice % 't').replace('@@CHOICE_P@@', choice % 'p')
    cols = 'display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px'
    orders = '''<div style="margin-top: 16px; overflow-x: auto">
<sc-if value="{{noOrders}}" hint-placeholder-val="{{ false }}"><p style="padding: 24px 0; font-size: 17px; color: #6e6e73">还没有订单。</p></sc-if>
<div role="table" aria-label="订单记录" style="min-width: 900px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
<div role="row" style="@@COLS@@; padding: 14px 0; font-size: 12px; color: #6e6e73">
<span role="columnheader">订单号</span><span role="columnheader">配置</span><span role="columnheader">租期</span><span role="columnheader">金额</span><span role="columnheader">支付方式</span><span role="columnheader">状态</span><span role="columnheader">操作</span>
</div>
<sc-for list="{{orders}}" as="o" hint-placeholder-count="4">
<div role="row" style="@@COLS@@; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7">
<span role="cell">{{o.no}}</span><span role="cell">{{o.spec}}</span><span role="cell">{{o.term}}</span><span role="cell">{{o.amount}}</span><span role="cell">{{o.pay}}</span>
<span role="cell"><span style="display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600">{{o.status}}</span></span>
<span role="cell"><a href="{{o.href}}" style="display: inline-flex; align-items: center; min-height: 44px">{{o.action}}</a></span>
</div>
</sc-for>
</div>
</div>'''.replace('@@COLS@@', cols)
    tickets = '''<div style="margin-top: 32px; display: flex; flex-direction: column; gap: 20px">
<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px 24px">
<p style="max-width: 640px; font-size: 17px; line-height: 1.47; color: #424245">遇到连接、网络或硬件问题，在这里告诉我们。我们按提交顺序处理，有回复时会发邮件通知你。</p>
<button type="button" class="{{composeClass}}" onClick="{{toggleCompose}}">{{composeText}}</button>
</div>
<sc-if value="{{composeOpen}}" hint-placeholder-val="{{ false }}">
<form onSubmit="{{sendTicket}}" style="@@PANEL@@; display: flex; flex-direction: column; gap: 22px">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">新建工单。</h2>
<div role="group" aria-labelledby="t-dev-h">
<p id="t-dev-h" style="@@LABEL@@">涉及的设备</p>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px">
<sc-for list="{{tdevices}}" as="x" hint-placeholder-count="3">
<button type="button" aria-pressed="{{x.on}}" onClick="{{x.pick}}" style="@@CHOICE_X@@"><span style="font-size: 17px; font-weight: 600">{{x.title}}</span><span style="font-size: 12px; color: #6e6e73">{{x.sub}}</span></button>
</sc-for>
</div>
</div>
<div role="group" aria-labelledby="t-cat-h">
<p id="t-cat-h" style="@@LABEL@@">问题类型</p>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr)); gap: 10px">
<sc-for list="{{tcats}}" as="c" hint-placeholder-count="6">
<button type="button" aria-pressed="{{c.on}}" onClick="{{c.pick}}" style="@@CHOICE_C@@; min-height: 52px"><span style="font-size: 14px; font-weight: 600">{{c.title}}</span></button>
</sc-for>
</div>
</div>
@@BODY@@
<sc-if value="{{hasTicketErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{ticketErr}}</p></sc-if>
<div><button type="submit" class="btn" disabled="{{ticketBusy}}">{{sendTicketText}}</button></div>
</form>
</sc-if>
<sc-if value="{{hasTicketInfo}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 17px; line-height: 1.47; color: #1d7a36">{{ticketInfo}}</p></sc-if>
<sc-if value="{{noTickets}}" hint-placeholder-val="{{ false }}"><p style="padding: 8px 0; font-size: 17px; color: #6e6e73">你还没有提交过工单。</p></sc-if>
<sc-for list="{{tickets}}" as="k" hint-placeholder-count="2">
<article style="@@PANEL@@">
<div style="display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 20px">
<div style="min-width: 0">
<h2 style="font-size: 21px; font-weight: 600; line-height: 1.19">{{k.title}}</h2>
<p style="margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{k.meta}}</p>
</div>
<span style="display: inline-flex; align-items: center; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 13px; font-weight: 600">{{k.statusText}}</span>
</div>
<sc-if value="{{k.showPreview}}" hint-placeholder-val="{{ true }}"><p style="margin-top: 14px; font-size: 17px; line-height: 1.47; color: #424245; overflow-wrap: anywhere">{{k.preview}}</p></sc-if>
<sc-if value="{{k.open}}" hint-placeholder-val="{{ false }}">
<div style="margin-top: 18px; display: flex; flex-direction: column; gap: 10px">
<sc-for list="{{k.messages}}" as="m" hint-placeholder-count="2">
<div style="background: {{m.bg}}; border-radius: 12px; padding: 14px 18px">
<p style="font-size: 12px; line-height: 1.33; color: #6e6e73">{{m.who}} · {{m.at}}</p>
<p style="margin-top: 6px; font-size: 17px; line-height: 1.47; white-space: pre-wrap; overflow-wrap: anywhere">{{m.body}}</p>
</div>
</sc-for>
</div>
<sc-if value="{{k.isClosed}}" hint-placeholder-val="{{ false }}"><p style="margin-top: 14px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{k.closedNote}}</p></sc-if>
<form onSubmit="{{k.send}}" style="margin-top: 16px; display: flex; flex-direction: column; gap: 12px">
<div class="ff">
<textarea id="{{k.replyId}}" rows="3" placeholder="{{k.replyHint}}"></textarea>
<label for="{{k.replyId}}">{{k.replyLabel}}</label>
</div>
<sc-if value="{{k.hasErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{k.err}}</p></sc-if>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px">
<button type="submit" class="btn" disabled="{{k.busy}}">{{k.sendText}}</button>
<sc-if value="{{k.canClose}}" hint-placeholder-val="{{ true }}"><button type="button" onClick="{{k.close}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{k.closeText}}</button></sc-if>
</div>
</form>
</sc-if>
<button type="button" onClick="{{k.toggle}}" aria-expanded="{{k.open}}" style="margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{k.toggleText}}</button>
</article>
</sc-for>
</div>'''.replace('@@PANEL@@', panel).replace('@@LABEL@@', LABEL).replace('@@CHOICE_X@@', choice % 'x').replace('@@CHOICE_C@@', choice % 'c') \
        .replace('@@BODY@@', textarea('t-body', '问题描述', '例如：从什么时候开始的、做过哪些操作、看到了什么提示', rows=5))
    settings = '''<form onSubmit="{{savePw}}" style="margin-top: 32px; max-width: 460px; display: flex; flex-direction: column; gap: 20px">
<div style="display: flex; flex-direction: column; gap: 8px"><span style="@@LABEL@@">登录邮箱</span><span style="font-size: 17px; line-height: 1.47">{{email}}</span></div>
@@OLD@@
@@NEW@@
<button type="submit" class="btn" disabled="{{pwBusy}}" style="align-self: flex-start">修改密码</button>
<sc-if value="{{hasPwMsg}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 14px; line-height: 1.43; color: {{pwInk}}">{{pwMsg}}</p></sc-if>
</form>'''.replace('@@LABEL@@', LABEL).replace('@@OLD@@', field('acc-old', '当前密码', 'password', 'autocomplete="current-password"')).replace(
        '@@NEW@@', field('acc-new', '新密码', 'password', 'autocomplete="new-password" placeholder="至少 8 位，包含字母和数字"'))
    body = '\n\n'.join([
        NAV,
        page_head('账户', '我的设备。', '{{email}} · <button type="button" onClick="{{logout}}" style="padding: 0; background: none; border: 0; color: #0066cc; font-size: inherit">退出登录</button>'),
        '''<main style="@@W@@; padding-top: 32px; padding-bottom: 104px">
<sc-if value="{{loading}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 17px; color: #6e6e73">{{loadingText}}</p></sc-if>
<sc-if value="{{ready}}" hint-placeholder-val="{{ true }}">
<div class="acct-tabs" style="display: flex; flex-wrap: wrap; gap: 0 36px; border-bottom: 1px solid #d2d2d7">
<sc-for list="{{tabs}}" as="t" hint-placeholder-count="4">
<button type="button" aria-pressed="{{t.on}}" onClick="{{t.pick}}" style="min-height: 48px; padding: 0; background: none; border: 0; border-bottom: 2px solid {{t.line}}; margin-bottom: -1px; font-size: 17px; font-weight: {{t.weight}}; color: {{t.ink}}">{{t.name}}</button>
</sc-for>
</div>
<sc-if value="{{showMac}}" hint-placeholder-val="{{ true }}">
@@DEVICES@@
</sc-if>
<sc-if value="{{showOrders}}" hint-placeholder-val="{{ false }}">
@@ORDERS@@
</sc-if>
<sc-if value="{{showTickets}}" hint-placeholder-val="{{ false }}">
@@TICKETS@@
</sc-if>
<sc-if value="{{showSettings}}" hint-placeholder-val="{{ false }}">
@@SETTINGS@@
</sc-if>
</sc-if>
</main>'''.replace('@@W@@', W).replace('@@DEVICES@@', devices).replace('@@ORDERS@@', orders).replace('@@TICKETS@@', tickets).replace('@@SETTINGS@@', settings),
        footer('', [('我的设备', None)]),
    ])
    script = open(__file__.rsplit('/', 2)[0] + '/acct_script.js', encoding='utf-8').read().replace('/*PRICES*/null', json.dumps(prices.script_data()))
    return page('我的设备', body, script, height=1700)


def auth(kind):
    f = field
    code_row = lambda fid: '''<div class="ff-row">
%s
<button type="button" onClick="{{sendCode}}" disabled="{{codeWait}}">{{codeBtn}}</button>
</div>''' % field(fid, '邮箱验证码', 'text', 'inputmode="numeric" autocomplete="one-time-code" maxlength="6" placeholder="6 位数字"', fit=True)
    msg = '''<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p></sc-if>
<sc-if value="{{hasInfo}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 14px; line-height: 1.43; color: #1d7a36">{{info}}</p></sc-if>'''
    if kind == 'login':
        form = '''<sc-if value="{{signIn}}" hint-placeholder-val="{{ true }}">
<form onSubmit="{{submit}}" style="margin-top: 40px; display: flex; flex-direction: column; gap: 18px">
@@EMAIL@@
@@PW@@
<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px">
<div style="display: flex; align-items: center; gap: 10px; min-height: 44px">
<input id="login-keep" type="checkbox" checked style="width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3">
<label for="login-keep" style="font-size: 14px; color: #424245">在这台设备上保持登录</label>
</div>
<button type="button" onClick="{{toReset}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px">忘记密码？</button>
</div>
@@MSG@@
<button type="submit" class="btn lg" disabled="{{busy}}">{{submitText}}</button>
</form>
</sc-if>
<sc-if value="{{resetting}}" hint-placeholder-val="{{ false }}">
<form onSubmit="{{submitReset}}" style="margin-top: 40px; display: flex; flex-direction: column; gap: 18px">
<p style="font-size: 17px; line-height: 1.47; color: #424245">输入注册邮箱，我们会发一个验证码给你，用它设置新密码。</p>
@@EMAIL@@
@@CODE@@
@@NEWPW@@
@@MSG@@
<button type="submit" class="btn lg" disabled="{{busy}}">{{resetText}}</button>
<button type="button" onClick="{{toLogin}}" style="align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px">返回登录</button>
</form>
</sc-if>'''.replace('@@EMAIL@@', f('login-email', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"')) \
            .replace('@@PW@@', field('login-pw', '密码', '{{pwType}}', 'autocomplete="current-password"', inner='<button type="button" onClick="{{toggle}}">{{btn}}</button>')) \
            .replace('@@CODE@@', code_row('reset-code')).replace('@@NEWPW@@', f('reset-pw', '新密码', 'password', 'autocomplete="new-password" placeholder="至少 8 位，包含字母和数字"')).replace('@@MSG@@', msg)
        title, sub, foot = '{{title}}', '{{sub}}', '<!--k:auth_foot_login-->'
        script = open(__file__.rsplit('/', 2)[0] + '/auth_script.js', encoding='utf-8').read().replace('/*KIND*/', "'login'")
        h = 900
    else:
        form = '''<form onSubmit="{{submit}}" style="margin-top: 40px; display: flex; flex-direction: column; gap: 18px">
@@EMAIL@@
@@CODE@@
@@PW@@
@@PW2@@
<div style="display: flex; align-items: flex-start; gap: 10px; padding: 6px 0">
<input id="reg-agree" type="checkbox" style="width: 20px; height: 20px; margin: 1px 0 0; flex: none; accent-color: #0071e3">
<label for="reg-agree" style="font-size: 14px; line-height: 1.55; color: #424245"><!--k:agree_register--></label>
</div>
@@MSG@@
<button type="submit" class="btn lg" disabled="{{busy}}">{{submitText}}</button>
</form>'''.replace('@@EMAIL@@', f('reg-email', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"')).replace('@@CODE@@', code_row('reg-code')) \
            .replace('@@PW@@', f('reg-pw', '设置密码', 'password', 'autocomplete="new-password" placeholder="至少 8 位，包含字母和数字"')).replace('@@PW2@@', f('reg-pw2', '确认密码', 'password', 'autocomplete="new-password"')).replace('@@MSG@@', msg)
        title, sub, foot = '创建账户。', '一个账户，管理你租用和托管的所有设备。', '<!--k:auth_foot_register-->'
        script = open(__file__.rsplit('/', 2)[0] + '/auth_script.js', encoding='utf-8').read().replace('/*KIND*/', "'register'")
        h = 1010
    body = '\n\n'.join([
        NAV,
        '''<main style="max-width: 420px; margin: 0 auto; padding: 64px 22px 104px">
<p style="font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center">账户</p>
<h1 style="margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08">%s</h1>
<p style="margin-top: 14px; text-align: center; %s">%s</p>
%s
<p style="margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73">%s</p>
</main>''' % (title, LEAD, sub, form, foot),
        footer('', [('登录' if kind == 'login' else '注册', None)]),
    ])
    props = '"mode":{"editor":"enum","options":["login","reset"],"default":"login","section":"Sample"}' if kind == 'login' else ''
    return page('登录' if kind == 'login' else '注册', body, script, props, height=h)
