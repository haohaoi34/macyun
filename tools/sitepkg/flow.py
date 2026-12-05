import json
from pathlib import Path
from . import prices
from .common import *

TOOLS_DIR = Path(__file__).resolve().parents[1]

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


def group(gid, title, hint, inner, level='h2', hint_ink='#86868b', gallery_view=None):
    gallery_attr = ' data-gallery-section="hardware" data-gallery-view="%s"' % gallery_view if gallery_view else ''
    return '''<section aria-labelledby="%s"%s>
<%s id="%s" style="%s"><span data-heading-label>%s</span> <span style="color: %s">%s</span></%s>
%s
</section>''' % (gid, gallery_attr, level, gid, GH, title, hint_ink, hint, level, inner)


# The AI providers the configurator knows: name, company, gallery picture and view, and the script's keys for the tiers
# and the ban protection. It shows those that tools/prices.json sells ('ai'; now only Claude).
AI_PROVIDERS = {'gpt': ('ChatGPT', 'OpenAI', 'chatgpt', 'aiGpt', 'gGpt'),
                'claude': ('Claude', 'Anthropic', 'claude', 'aiClaude', 'gClaude'),
                'gemini': ('Gemini', 'Google', 'gemini', 'aiGemini', 'gGemini')}


def configurator_gallery():
    slides = []
    for prefix, model, last in (('mini', 'Mac mini', 'setup'), ('studio', 'Mac Studio', 'bottom')):
        for index, (filename, angle) in enumerate(zip(('front', 'rear', 'top', 'angle'), ('front', 'rear', 'top', last))):
            slides.append(
                '<div class="cfg-gallery-slide" data-gallery-slide="hardware" data-gallery-for="%s" data-gallery-view="%s"%s>'
                '<img src="@@GALLERY_ASSETS@@/%s-%s.jpg" width="1600" height="1025" '
                'alt="%s · <!--k:gallery_%s-->"%s decoding="async"></div>'
                % (model, angle, ' hidden' if index else '', prefix, filename, model, angle,
                   ' loading="lazy"' if index else '')
            )
    for label, _, filename, _, _ in (AI_PROVIDERS[k] for k in prices.ai_providers()):
        slides.append(
            '<div class="cfg-gallery-slide" data-gallery-slide="ai" data-gallery-view="%s" hidden>'
            '<p class="cfg-gallery-caption" aria-hidden="true">%s</p>'
            '<img src="@@GALLERY_ASSETS@@/ai-%s.jpg" width="1600" height="1025" alt="%s" loading="lazy" decoding="async"></div>'
            % (filename, label, filename, label)
        )
    return """<section class="cfg-gallery" data-configurator-gallery data-gallery-model="{{sum.product}}" aria-label="<!--k:gallery_label-->">
<div class="cfg-gallery-media">%s</div>
<div class="cfg-gallery-controls">
<button type="button" data-gallery-toggle data-gallery-play="<!--k:gallery_play-->" data-gallery-pause="<!--k:gallery_pause-->" aria-label="<!--k:gallery_pause-->"></button>
<button type="button" data-gallery-step="-1" aria-label="<!--k:gallery_previous-->" disabled><span aria-hidden="true">‹</span></button>
<div class="cfg-gallery-dots" data-gallery-dots></div>
<button type="button" data-gallery-step="1" aria-label="<!--k:gallery_next-->"><span aria-hidden="true">›</span></button>
</div>
<p class="cfg-gallery-status" data-gallery-status aria-live="polite"></p>
</section>""" % '\n'.join(slides)


GUEST_HINT = 'flex: 1 1 100%; margin-top: -4px; font-size: 14px; line-height: 1.43; color: #424245'


def contact_fields(prefix, memo_hint, email=True):
    """email=True: an email field. email='guest' (the configurator): signed in, a line saying where emails go; signed
    out, an email field for buying without an account, with a line on how to get the Mac afterwards."""
    im = field(prefix + 'im', '微信号或 Telegram', 'text', 'placeholder="方便我们及时联系你"', style='flex: 1 1 220px')
    memo = textarea(prefix + 'memo', '备注 <span>（选填）</span>', memo_hint, style='flex: 1 1 100%')
    if email == 'guest':
        parts = ['<sc-if value="{{memberMode}}" hint-placeholder-val="{{ true }}"><p style="flex: 1 1 100%; font-size: 14px; line-height: 1.43; color: #424245">{{notify}}</p></sc-if>',
                 '<sc-if value="{{guestMode}}" hint-placeholder-val="{{ false }}">%s</sc-if>' % field(
                     prefix + 'gmail', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"', style='flex: 1 1 220px'),
                 im,
                 '<sc-if value="{{guestMode}}" hint-placeholder-val="{{ false }}"><p style="%s">不用注册也能买。付款后我们会发邮件到这个邮箱，'
                 '用它注册（已有账户直接登录）就能在「我的设备」里查看连接信息。</p></sc-if>' % GUEST_HINT,
                 memo]
    else:
        mail = field(prefix + 'email', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"', style='flex: 1 1 220px')
        parts = [mail, im, memo]
    return '<div style="margin-top: 18px; display: flex; flex-wrap: wrap; gap: 16px">\n%s\n</div>' % '\n'.join(parts)


def order(start, title, height):
    guard = lambda g: '''<sc-if value="{{%(g)s.show}}" hint-placeholder-val="{{ false }}">
<button type="button" aria-pressed="{{%(g)s.on}}" onClick="{{%(g)s.pick}}" style="margin-top: 12px; width: 100%%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{%(g)s.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f">
<span style="display: flex; align-items: center; gap: 12px; min-width: 0"><span aria-hidden="true" style="flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{%(g)s.box}}; background: {{%(g)s.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1">{{%(g)s.mark}}</span><span style="display: flex; flex-direction: column; gap: 3px; min-width: 0"><span style="%(t17)s">{{%(g)s.title}}</span><span style="%(t12)s; color: #6e6e73">{{%(g)s.sub}}</span></span></span>
<span style="flex: none; %(t12)s; white-space: nowrap; font-variant-numeric: tabular-nums">{{%(g)s.price}}</span>
</button>
</sc-if>''' % {'g': g, 't17': T17, 't12': T12}
    def ai_block(name, lst, note, guard_key):
        view = name.lower()
        heading = 'g-ai-' + view
        return '''<section aria-labelledby="%s" data-gallery-section="ai" data-gallery-view="%s" style="margin-top: 22px">
<h3 id="%s" style="font-size: 17px; font-weight: 600; line-height: 1.24">%s <span style="font-weight: 400; color: #6e6e73">%s</span></h3>
%s
%s
</section>''' % (heading, view, heading, name, note, grid_cards(lst, 4, top=10, h=76), guard(guard_key))

    benefits = '''<ul class="cfg-benefits" style="padding-top: 26px; border-top: 1px solid #d2d2d7; list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; text-align: center; @@T12@@; line-height: 1.4; color: #6e6e73">
<li style="display: flex; flex-direction: column; align-items: center; gap: 10px">@@I1@@<span><span style="display: block; font-weight: 600; color: #1d1d1f">独享实体机</span>金边机房托管</span></li>
<li style="display: flex; flex-direction: column; align-items: center; gap: 10px">@@I2@@<span><span style="display: block; font-weight: 600; color: #1d1d1f">独享宽带，独立 IP</span>电费与网络全含</span></li>
<li style="display: flex; flex-direction: column; align-items: center; gap: 10px">@@I3@@<span><span style="display: block; font-weight: 600; color: #1d1d1f">自动开通</span><span style="color: {{stockInk}}">{{stockText}}</span></span></li>
</ul>'''.replace('@@T12@@', T12).replace('@@I1@@', icon('box', 26)).replace('@@I2@@', icon('home', 26)).replace('@@I3@@', icon('clock', 26))

    sold = prices.ai_providers()
    ai_section = '''<section aria-labelledby="g-ai" data-gallery-section="ai" data-gallery-view="%s">
<h2 id="g-ai" style="%s"><span data-heading-label>AI 订阅。</span> <span style="color: #86868b">要不要一起开通？</span></h2>
<p style="margin-top: 10px; font-size: 14px; line-height: 1.43; color: #6e6e73">%s</p>
%s
</section>''' % (AI_PROVIDERS[sold[0]][2] if sold else '', GH,
                 '可选。订阅由我们直接在你的机器上开通，每家可选一档；选好档位后，还可以加购账号保障。' if len(sold) > 1
                 else '可选。订阅由我们直接在你的机器上开通；选好档位后，还可以加购账号保障。',
                 '\n'.join(ai_block(AI_PROVIDERS[k][0], AI_PROVIDERS[k][3], AI_PROVIDERS[k][1], AI_PROVIDERS[k][4]) for k in sold))
    if not sold:
        ai_section = ''          # no AI subscriptions in the price list: no AI step at all

    options = '\n\n'.join(part for part in [
        group('g-prod', '机型。', '想租哪一款？', row_cards('products', 2), gallery_view='front'),
        group('g-chip', '芯片。', '选一款性能合适的。', row_cards('chips', 3), gallery_view='front'),
        '<sc-if value="{{hasVariants}}" hint-placeholder-val="{{ false }}">\n' + group(
            'g-core', '处理器。', '需要多少核心？', row_cards('variants', 2), gallery_view='front') + '\n</sc-if>',
        group('g-mem', '内存。', '需要多大的统一内存？', row_cards('mems', 3, disabled=True, h=64), gallery_view='top'),
        group('g-ssd', '存储。', '需要多大的固态硬盘？', row_cards('ssds', 4, h=64), gallery_view='rear'),
        ai_section,
        group('g-term', '租期。', '租得越久，月价越低。', grid_cards('terms', 4, h=96), gallery_view='front'),
    ] if part)

    summary = '''<aside class="config-summary" aria-labelledby="sum-card" style="flex: 1 1 400px; min-width: 0; @@CARD@@">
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
<sc-if value="{{sum.hasAiDiscount}}" hint-placeholder-val="{{ false }}">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">{{sum.aiDiscountLabel}}</dt><dd style="text-align: right; color: #b64400">− {{sum.aiDiscount}}</dd></div>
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
<p style="margin-top: 8px; @@T12@@; color: #6e6e73">折扣码只抵扣机器租金，不抵扣 AI 订阅和账号保障。</p>
</div>
<div style="margin-top: 24px; display: flex; align-items: flex-start; gap: 10px">
<input id="agree" type="checkbox" onClick="{{agreed}}" style="width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3">
<label for="agree" style="font-size: 12px; line-height: 1.67; color: #424245"><!--k:agree_order--></label>
</div>
<sc-if value="{{sample}}" hint-placeholder-val="{{ true }}">
<a class="btn lg" href="Pay.dc.html" style="margin-top: 20px">提交订单并付款</a>
</sc-if>
<sc-if value="{{live}}" hint-placeholder-val="{{ false }}">
<button type="button" class="btn lg" onClick="{{submit}}" disabled="{{submitDisabled}}" style="margin-top: 20px">{{submitText}}</button>
<sc-if value="{{paymentNotice}}"><p role="status" style="margin-top: 12px">{{paymentNotice}}</p></sc-if>
<sc-if value="{{retryOptions}}"><button type="button" class="btn2" style="margin-top: 12px" onClick="{{retry}}">{{retryText}}</button></sc-if>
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
        '''<header class="cfg-config-header cfg-shell cfg-price">
<p style="font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73">自选配置</p>
<h1 style="margin-top: 6px; font-size: clamp(34px, 4.4vw, 56px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08">租用 {{sum.product}}。</h1>
</header>''',
        '''<div class="cfg-topbar">
<div class="cfg-topbar-inner cfg-shell">
<p class="cfg-topbar-model">{{sum.product}}</p>
<div class="cfg-topbar-price">
<p>{{sum.monthly}}<span> /月</span></p>
<p class="cfg-topbar-note">当前配置的月费，含电费与网络</p>
</div>
</div>
</div>''',
        '<main class="cfg-layout cfg-shell">\n%s\n<div class="cfg-options">\n%s\n</div>\n</main>' % (configurator_gallery(), options),
        '<div class="cfg-shell cfg-benefits-wrap">%s</div>' % benefits,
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
        .replace('@@CONTACT@@', group('g-contact', '联系方式。', '有事怎么找到你？', contact_fields('', '例如：希望预装的软件，或对系统版本的要求', email='guest'), 'h3', '#6e6e73'))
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
    script = (TOOLS_DIR / 'order_script.js').read_text(encoding='utf-8').replace("(this.props.start ?? 'Mac mini')", "(this.props.start ?? '%s')" % start) \
        .replace('/*PRICES*/null', 'MacyunRT.prices(%s, this)' % json.dumps(prices.script_data())) \
        .replace('/*AI_KEYS*/null', json.dumps(prices.ai_providers()))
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
  didMount() { if (this.props.live) MacyunRT.captchaWarm(); }
  renderVals() {
    /*PRE:apply,acct*/
    const s = this.state || {};
    const live = !!this.props.live;
    const val = (id) => { const n = typeof document !== 'undefined' && document.getElementById(id); return n ? n.value.trim() : ''; };
    const kinds = ['Mac mini', 'Mac Studio', 'desktop', 'other'];
    // Sample colocation prices; the live site reads them from the back office. A price of 0 means a quote is needed.
    const data = [
      { name: 'Mac mini', price: MacyunRT.hostPrice('Mac mini', @@H1@@, this) },
      { name: 'Mac Studio', price: MacyunRT.hostPrice('Mac Studio', @@H2@@, this) },
      { name: L.dev_desktop, price: MacyunRT.hostPrice('desktop', @@H3@@, this) },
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
        MacyunRT.captcha('hosting').then((captcha) => MacyunRT.api('POST', '/api/hosting', { device_type: kinds[type], spec: val('h-model'), quantity: qty, email,
                                                contact: val('h-im'), note: val('h-memo'), lang: L.lang, captcha })).then((r) => {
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
<sc-if value="{{d.hasAiDiscount}}" hint-placeholder-val="{{ false }}">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">{{d.aiDiscountLabel}}</dt><dd style="text-align: right; color: #b64400">− {{d.aiDiscount}}</dd></div>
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
<sc-if value="{{statusUnavailable}}"><p role="alert" style="margin-top: 16px">{{statusText}}</p></sc-if>
<sc-if value="{{retryStatus}}"><button type="button" class="btn2" onClick="{{retry}}" style="margin-top: 16px">{{retryText}}</button></sc-if>
</main>'''.replace('@@W@@', W).replace('@@CARD@@', CARD.replace('#fff', '#f5f5f7'))
        .replace('@@D1@@', dd('机型', '{{d.product}}')).replace('@@D2@@', dd('处理器', '{{d.cores}}')).replace('@@D3@@', dd('内存', '{{d.mem}}'))
        .replace('@@D4@@', dd('存储', '{{d.ssd}}')).replace('@@D5@@', dd('机房与网络', '柬埔寨金边 · 独享千兆宽带 · 独立 IP')).replace('@@D6@@', dd('AI 订阅', '{{d.ai}}'))
        .replace('@@D7@@', dd('租期', '{{d.term}}')).replace('@@D8@@', dd('支付方式', '{{d.pay}}'))
        .replace('@@ROW@@', ROW.replace('#e8e8ed', '#d2d2d7')),
        footer('', [('我的设备', 'Account.dc.html'), ('订单详情', None)]),
    ])
    script = (TOOLS_DIR / 'pay_script.js').read_text(encoding='utf-8').replace('/*PRICES*/null', 'MacyunRT.prices(%s, this)' % json.dumps(prices.script_data()))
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
<sc-if value="{{d.hasSelf}}" hint-placeholder-val="{{ true }}">
<div style="margin-top: 16px; background: #fff; border-radius: 12px; padding: 16px 24px">
<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 24px">
<div style="min-width: 0; max-width: 640px">
<h3 style="font-size: 14px; font-weight: 600; line-height: 1.43">{{d.selfTitle}}</h3>
<p role="status" style="margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{d.selfInk}}">{{d.selfText}}</p>
</div>
<sc-if value="{{d.selfButtons}}" hint-placeholder-val="{{ true }}">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 24px">
<button type="button" onClick="{{d.reboot}}" disabled="{{d.selfBusy}}" style="@@LINK@@; padding: 0; background: none; border: 0; color: #0066cc">{{d.rebootText}}</button>
<sc-if value="{{d.canReset}}" hint-placeholder-val="{{ true }}"><button type="button" onClick="{{d.toggleReset}}" disabled="{{d.selfBusy}}" aria-expanded="{{d.resetOpen}}" style="@@LINK@@; padding: 0; background: none; border: 0; color: #b3261e">{{d.resetText}}</button></sc-if>
</div>
</sc-if>
</div>
<sc-if value="{{d.resetOpen}}" hint-placeholder-val="{{ false }}">
<form onSubmit="{{d.resetGo}}" style="margin-top: 16px; display: flex; flex-direction: column; gap: 14px">
<p role="alert" style="max-width: 680px; font-size: 14px; line-height: 1.43; color: #b3261e">{{d.resetWarn}}</p>
@@RESETPW@@
<div><button type="submit" class="btn" disabled="{{d.selfBusy}}" style="background: #b3261e">{{d.resetGoText}}</button></div>
</form>
</sc-if>
<sc-if value="{{d.hasSelfErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin-top: 10px; font-size: 14px; line-height: 1.43; color: #b3261e">{{d.selfErr}}</p></sc-if>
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
<sc-if value="{{d.canAuto}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{d.toggleAuto}}" aria-pressed="{{d.autoOn}}" style="@@LINK@@; padding: 0; background: none; border: 0; color: #0066cc">{{d.autoText}}</button></sc-if>
<sc-if value="{{d.canRenew}}" hint-placeholder-val="{{ true }}"><button type="button" class="btn" onClick="{{d.toggleRenew}}">{{d.renewBtn}}</button></sc-if>
</div>
</div>
<sc-if value="{{d.autoOn}}" hint-placeholder-val="{{ false }}">
<p style="margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36">{{d.autoNote}}</p>
</sc-if>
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
        .replace('@@THUMB@@', thumb('box', 'white')).replace('@@CHOICE_T@@', choice % 't').replace('@@CHOICE_P@@', choice % 'p') \
        .replace('@@RESETPW@@', field('reset-pw', '当前密码', 'password', 'autocomplete="current-password"', style='max-width: 360px'))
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
<span role="cell" style="display: flex; flex-wrap: wrap; gap: 0 14px"><a href="{{o.href}}" style="display: inline-flex; align-items: center; min-height: 44px">{{o.action}}</a><sc-if value="{{o.hasReceipt}}" hint-placeholder-val="{{ false }}"><a href="{{o.receiptHref}}" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; min-height: 44px">{{o.receiptText}}</a></sc-if></span>
</div>
</sc-for>
</div>
</div>
<section id="cards" aria-labelledby="cards-h" style="margin-top: 48px">
<h2 id="cards-h" style="font-size: 24px; font-weight: 600; line-height: 1.17"><!--k:shop_orders--></h2>
<sc-if value="{{noCardOrders}}" hint-placeholder-val="{{ false }}"><p style="padding: 16px 0 8px; font-size: 17px; color: #6e6e73">还没有订单。<a href="Cards.dc.html">去选购 ›</a></p></sc-if>
<sc-if value="{{hasCardOrders}}" hint-placeholder-val="{{ true }}">
<div style="margin-top: 8px; overflow-x: auto">
<div role="table" aria-labelledby="cards-h" style="min-width: 760px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
<div role="row" style="@@CCOLS@@; padding: 14px 0; font-size: 12px; color: #6e6e73">
<span role="columnheader">订单号</span><span role="columnheader">商品</span><span role="columnheader">数量</span><span role="columnheader">金额</span><span role="columnheader">状态</span><span role="columnheader">操作</span>
</div>
<sc-for list="{{cardOrders}}" as="o" hint-placeholder-count="2">
<div role="row" style="@@CCOLS@@; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7">
<span role="cell">{{o.no}}</span><span role="cell">{{o.item}}</span><span role="cell">{{o.qty}}</span><span role="cell">{{o.amount}}</span>
<span role="cell"><span style="display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600">{{o.status}}</span></span>
<span role="cell" style="display: flex; flex-wrap: wrap; gap: 0 14px"><a href="{{o.href}}" style="display: inline-flex; align-items: center; min-height: 44px">{{o.action}}</a><sc-if value="{{o.hasReceipt}}" hint-placeholder-val="{{ false }}"><a href="{{o.receiptHref}}" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; min-height: 44px">{{o.receiptText}}</a></sc-if></span>
</div>
</sc-for>
</div>
</div>
</sc-if>
</section>'''.replace('@@COLS@@', cols).replace('@@CCOLS@@', 'display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px')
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
    stat = '<div><p style="font-size: 14px; font-weight: 600; color: #6e6e73">%s</p><p style="margin-top: 4px; font-size: %dpx; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: %s">%s</p></div>'
    wallet = '''<div style="margin-top: 32px; display: flex; flex-direction: column; gap: 20px">
<sc-if value="{{hasWInfo}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 17px; line-height: 1.47; color: {{wInfoInk}}">{{wInfo}}</p></sc-if>
<sc-if value="{{retryTopup}}"><button class="btn2" type="button" onClick="{{checkTopup}}" style="margin-top: 12px">{{retryText}}</button></sc-if>
<div style="@@PANEL@@">
<div style="display: flex; flex-wrap: wrap; align-items: flex-end; gap: 24px 64px">
@@BAL@@
<sc-if value="{{wHasCredit}}" hint-placeholder-val="{{ true }}">
<div style="display: flex; flex-wrap: wrap; gap: 24px 48px">
@@CREDIT@@
@@AVAIL@@
</div>
</sc-if>
</div>
<p style="margin-top: 16px; max-width: 680px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{wNote}}</p>
<sc-if value="{{wHasDebt}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin-top: 12px; max-width: 680px; font-size: 17px; line-height: 1.47; font-weight: 600; color: {{wDebtInk}}">{{wDebt}}</p></sc-if>
</div>
<form onSubmit="{{topupGo}}" style="@@PANEL@@; display: flex; flex-direction: column; gap: 22px">
<div>
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">充值。</h2>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">充值到账后，下单和续费时选「账户余额」就能直接扣款，不用每次付款。余额以美元计。</p>
</div>
<div role="group" aria-labelledby="w-amt-h">
<p id="w-amt-h" style="@@LABEL@@">充值金额</p>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(130px, 100%), 1fr)); gap: 10px">
<sc-for list="{{amounts}}" as="m" hint-placeholder-count="5">
<button type="button" aria-pressed="{{m.on}}" onClick="{{m.pick}}" style="@@CHOICE_M@@; min-height: 56px"><span style="font-size: 17px; font-weight: 600">{{m.title}}</span></button>
</sc-for>
</div>
</div>
<sc-if value="{{wCustom}}" hint-placeholder-val="{{ false }}">
@@CUSTOM@@
</sc-if>
<div role="group" aria-labelledby="w-pay-h">
<p id="w-pay-h" style="@@LABEL@@">付款方式</p>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px">
<sc-for list="{{tpays}}" as="p" hint-placeholder-count="2">
<button type="button" aria-pressed="{{p.on}}" onClick="{{p.pick}}" style="@@CHOICE_P@@"><span style="font-size: 17px; font-weight: 600">{{p.title}}</span><span style="font-size: 12px; color: #6e6e73">{{p.sub}}</span></button>
</sc-for>
</div>
</div>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px">
<button type="submit" class="btn" disabled="{{topupBusy}}">{{topupText}}</button>
<span style="font-size: 12px; line-height: 1.5; color: #6e6e73">{{topupNote}}</span>
</div>
<sc-if value="{{hasTopupErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{topupErr}}</p></sc-if>
<sc-if value="{{showDevTopup}}" hint-placeholder-val="{{ false }}"><div><button type="button" class="btn2" onClick="{{devTopup}}">{{devTopupText}}</button></div></sc-if>
</form>
<div>
<h2 style="margin-top: 20px; font-size: 24px; font-weight: 600; line-height: 1.17">余额明细</h2>
<sc-if value="{{noTxns}}" hint-placeholder-val="{{ false }}"><p style="padding: 20px 0; font-size: 17px; color: #6e6e73">还没有余额变动。</p></sc-if>
<div style="margin-top: 12px; overflow-x: auto">
<div role="table" aria-label="余额明细" style="min-width: 640px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
<div role="row" style="@@TCOLS@@; padding: 14px 0; font-size: 12px; color: #6e6e73">
<span role="columnheader">时间</span><span role="columnheader">明细</span><span role="columnheader" style="text-align: right">金额</span><span role="columnheader" style="text-align: right">余额</span>
</div>
<sc-for list="{{txns}}" as="x" hint-placeholder-count="4">
<div role="row" style="@@TCOLS@@; align-items: center; min-height: 60px; border-top: 1px solid #d2d2d7">
<span role="cell">{{x.at}}</span><span role="cell"><span style="font-weight: 600">{{x.kind}}</span> <span style="color: #6e6e73">{{x.detail}}</span><sc-if value="{{x.hasReceipt}}" hint-placeholder-val="{{ false }}"> · <a href="{{x.receiptHref}}" target="_blank" rel="noopener">{{x.receiptText}}</a></sc-if></span><span role="cell" style="text-align: right; font-weight: 600; color: {{x.ink}}">{{x.amount}}</span><span role="cell" style="text-align: right">{{x.after}}</span>
</div>
</sc-for>
</div>
</div>
<sc-if value="{{moreTxns}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{loadMore}}" style="margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{moreText}}</button></sc-if>
</div>
</div>'''.replace('@@PANEL@@', panel).replace('@@LABEL@@', LABEL).replace('@@CHOICE_M@@', choice % 'm').replace('@@CHOICE_P@@', choice % 'p') \
        .replace('@@BAL@@', stat % ('账户余额', 48, '{{wBalInk}}', '{{wBalance}}')).replace('@@CREDIT@@', stat % ('欠费额度', 28, '#1d1d1f', '{{wCredit}}')) \
        .replace('@@AVAIL@@', stat % ('可用', 28, '#1d1d1f', '{{wAvail}}')) \
        .replace('@@CUSTOM@@', field('w-amount', '其他金额（美元）', 'text', 'inputmode="numeric" maxlength="5" placeholder="10 – 10000"', style='max-width: 320px')) \
        .replace('@@TCOLS@@', 'display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px')
    keys_form = '''<form onSubmit="{{makeKey}}" style="@@PANEL@@; display: flex; flex-direction: column; gap: 22px">
<h3 style="font-size: 21px; font-weight: 600; line-height: 1.19">创建密钥</h3>
@@KNAME@@
<div role="group" aria-labelledby="k-scope-h">
<p id="k-scope-h" style="@@LABEL@@">权限</p>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr)); gap: 10px">
<sc-for list="{{scopes}}" as="c" hint-placeholder-count="2">
<button type="button" aria-pressed="{{c.on}}" onClick="{{c.pick}}" style="@@CHOICE_C@@"><span style="font-size: 17px; font-weight: 600">{{c.title}}</span><span style="font-size: 12px; color: #6e6e73">{{c.sub}}</span></button>
</sc-for>
</div>
</div>
@@KIPS@@
<p style="margin-top: -12px; font-size: 12px; line-height: 1.5; color: #6e6e73">每行一个 IP 地址或网段，例如 203.0.113.10 或 203.0.113.0/24。留空表示不限。</p>
<sc-if value="{{needPw}}" hint-placeholder-val="{{ false }}">
@@KPW@@
<p style="margin-top: 8px; font-size: 12px; line-height: 1.5; color: #6e6e73">交易密钥可以花你的余额，创建时需要再确认一次登录密码。</p>
</sc-if>
<sc-if value="{{hasKeyErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{keyErr}}</p></sc-if>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px"><button type="submit" class="btn" disabled="{{keyBusy}}">{{keyBtn}}</button><span style="font-size: 12px; color: #6e6e73">{{keysLeft}}</span></div>
</form>'''.replace('@@PANEL@@', panel).replace('@@LABEL@@', LABEL).replace('@@CHOICE_C@@', choice % 'c') \
        .replace('@@KNAME@@', field('k-name', '名称', 'text', 'maxlength="60" placeholder="例如：CI 构建服务器"', style='max-width: 460px')) \
        .replace('@@KIPS@@', textarea('k-ips', 'IP 白名单（选填）', '203.0.113.10', rows=2, style='max-width: 460px')) \
        .replace('@@KPW@@', field('k-pw', '当前密码', 'password', 'autocomplete="current-password"', style='max-width: 460px'))
    hooks = '''<div style="margin-top: 36px; display: flex; flex-direction: column; gap: 20px">
<div>
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">Webhook</h2>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">不用反复查询：机器开通、续费、即将到期、重置完成等事件发生时，我们把 JSON 推送到你服务器的地址，每个请求都带签名。格式和校验方法见 API 文档。</p>
</div>
<sc-if value="{{hasNewSecret}}" hint-placeholder-val="{{ false }}">
<div style="@@PANEL@@; background: #e8f2fd">
<h3 style="font-size: 21px; font-weight: 600; line-height: 1.19">{{whSecretTitle}}</h3>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">{{whSecretNote}}</p>
<p style="margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; @@MONO@@; font-size: 15px; overflow-wrap: anywhere; user-select: all">{{newSecret}}</p>
<div style="margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px"><button type="button" class="btn" onClick="{{copySecret}}">{{copySecretText}}</button><button type="button" class="btn2" onClick="{{doneSecret}}">{{doneKeyText}}</button></div>
</div>
</sc-if>
<sc-if value="{{hasWhInfo}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 17px; line-height: 1.47; color: #1d7a36">{{whInfo}}</p></sc-if>
<sc-for list="{{hooks}}" as="h" hint-placeholder-count="1">
<article style="@@PANEL@@">
<div style="display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px">
<div style="min-width: 0">
<p style="@@MONO@@; font-size: 15px; overflow-wrap: anywhere">{{h.url}}</p>
<p style="margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{h.events}}</p>
<p style="margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{h.ink}}">{{h.state}}</p>
</div>
<div style="display: flex; flex-wrap: wrap; gap: 4px 24px">
<sc-if value="{{h.canEnable}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{h.enable}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{h.enableText}}</button></sc-if>
<button type="button" onClick="{{h.test}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{h.testText}}</button>
<button type="button" onClick="{{h.remove}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px">{{h.removeText}}</button>
</div>
</div>
</article>
</sc-for>
<sc-if value="{{canAddHook}}" hint-placeholder-val="{{ true }}">
<form onSubmit="{{addHook}}" style="@@PANEL@@; display: flex; flex-direction: column; gap: 22px">
<h3 style="font-size: 21px; font-weight: 600; line-height: 1.19">添加地址</h3>
@@WURL@@
<div role="group" aria-labelledby="w-ev-h">
<p id="w-ev-h" style="@@LABEL@@">推送的事件</p>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px">
<sc-for list="{{whEvents}}" as="v" hint-placeholder-count="4">
<button type="button" aria-pressed="{{v.on}}" onClick="{{v.pick}}" style="@@CHOICE_V@@; min-height: 52px"><span style="font-size: 14px; font-weight: 600; @@MONO@@">{{v.title}}</span><span style="font-size: 12px; color: #6e6e73">{{v.sub}}</span></button>
</sc-for>
</div>
</div>
@@WPW@@
<sc-if value="{{hasHookErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{hookErr}}</p></sc-if>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px"><button type="submit" class="btn" disabled="{{hookBusy}}">{{hookBtn}}</button><span style="font-size: 12px; color: #6e6e73">{{hooksLeft}}</span></div>
</form>
</sc-if>
</div>'''.replace('@@PANEL@@', panel).replace('@@LABEL@@', LABEL).replace('@@MONO@@', mono).replace('@@CHOICE_V@@', choice % 'v') \
        .replace('@@WURL@@', field('w-url', 'Webhook 地址', 'text', 'maxlength="500" inputmode="url" placeholder="https://"', style='max-width: 560px')) \
        .replace('@@WPW@@', field('w-pw', '当前密码', 'password', 'autocomplete="current-password"', style='max-width: 360px'))
    api = '''<div style="margin-top: 32px; display: flex; flex-direction: column; gap: 20px">
<sc-if value="{{apiIntro}}" hint-placeholder-val="{{ false }}">
<div style="@@PANEL@@">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">用 API 开通机器。</h2>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">适合需要批量或自动开通 Mac 的团队：你的程序可以查询配置和库存、从账户余额下单开通、续费，并读取连接信息。API 权限需要单独申请，审核通过后就能创建密钥。</p>
<a href="Developers.dc.html" style="@@LINK@@">阅读 API 文档 ›</a>
</div>
</sc-if>
<sc-if value="{{apiRejected}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 17px; line-height: 1.47; color: #b64400">{{apiRejectedText}}</p></sc-if>
<sc-if value="{{apiForm}}" hint-placeholder-val="{{ false }}">
<form onSubmit="{{applyApi}}" style="@@PANEL@@; display: flex; flex-direction: column; gap: 22px">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">申请 API 权限。</h2>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); gap: 16px">
@@ACOMPANY@@
@@ASITE@@
</div>
@@AUSE@@
<div role="group" aria-labelledby="a-vol-h">
<p id="a-vol-h" style="@@LABEL@@">预计每月开通</p>
<div style="margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(140px, 100%), 1fr)); gap: 10px">
<sc-for list="{{volumes}}" as="v" hint-placeholder-count="4">
<button type="button" aria-pressed="{{v.on}}" onClick="{{v.pick}}" style="@@CHOICE_V@@; min-height: 52px"><span style="font-size: 14px; font-weight: 600">{{v.title}}</span></button>
</sc-for>
</div>
</div>
@@ACONTACT@@
<sc-if value="{{hasApplyErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{applyErr}}</p></sc-if>
<div><button type="submit" class="btn" disabled="{{applyBusy}}">{{applyBtn}}</button></div>
</form>
</sc-if>
<sc-if value="{{apiPending}}" hint-placeholder-val="{{ false }}">
<div style="@@PANEL@@">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">申请已提交。</h2>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">我们会尽快审核，结果会发到你的邮箱。审核期间可以先读一读 API 文档。</p>
<a href="Developers.dc.html" style="@@LINK@@">阅读 API 文档 ›</a>
</div>
</sc-if>
<sc-if value="{{apiClosed}}" hint-placeholder-val="{{ false }}">
<div style="@@PANEL@@">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">暂不接受新的 API 申请。</h2>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">如果你需要批量开通，请提交工单告诉我们。</p>
</div>
</sc-if>
<sc-if value="{{apiSuspended}}" hint-placeholder-val="{{ false }}">
<div style="@@PANEL@@">
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">API 权限已停用。</h2>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">你的密钥目前都无法使用。如有疑问，请提交工单联系我们。</p>
</div>
</sc-if>
<sc-if value="{{apiOn}}" hint-placeholder-val="{{ true }}">
<div style="display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px">
<p style="max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">程序在请求头里带上密钥就能调用。只读密钥只能查询；交易密钥可以下单、续费，并能读取机器的连接信息，请只交给你信任的程序。</p>
<a href="Developers.dc.html" style="@@LINK@@">API 文档 ›</a>
</div>
<sc-if value="{{hasNewKey}}" hint-placeholder-val="{{ false }}">
<div style="@@PANEL@@; background: #e8f2fd">
<h3 style="font-size: 21px; font-weight: 600; line-height: 1.19">新密钥已创建。</h3>
<p style="margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245">这是唯一一次显示完整密钥，请现在复制，保存到安全的地方。</p>
<p style="margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; @@MONO@@; font-size: 15px; overflow-wrap: anywhere; user-select: all">{{newKey}}</p>
<div style="margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px"><button type="button" class="btn" onClick="{{copyKey}}">{{copyKeyText}}</button><button type="button" class="btn2" onClick="{{doneKey}}">{{doneKeyText}}</button></div>
</div>
</sc-if>
<sc-if value="{{noKeys}}" hint-placeholder-val="{{ false }}"><p style="padding: 8px 0; font-size: 17px; color: #6e6e73">还没有密钥。</p></sc-if>
<sc-for list="{{keys}}" as="k" hint-placeholder-count="2">
<article style="@@PANEL@@; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px">
<div style="min-width: 0">
<h3 style="font-size: 21px; font-weight: 600; line-height: 1.19">{{k.name}} <span style="display: inline-flex; align-items: center; min-height: 26px; margin-left: 8px; padding: 0 12px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 12px; font-weight: 600; vertical-align: middle">{{k.scope}}</span></h3>
<p style="margin-top: 6px; @@MONO@@; font-size: 14px; color: #424245">{{k.hint}}</p>
<p style="margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{k.meta}}</p>
<p style="margin-top: 2px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{k.ips}}</p>
</div>
<button type="button" onClick="{{k.revoke}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px">{{k.revokeText}}</button>
</article>
</sc-for>
@@KEYFORM@@
@@HOOKS@@
</sc-if>
</div>'''.replace('@@PANEL@@', panel).replace('@@LABEL@@', LABEL).replace('@@LINK@@', link).replace('@@MONO@@', mono).replace('@@CHOICE_V@@', choice % 'v') \
        .replace('@@ACOMPANY@@', field('a-company', '公司或团队（选填）', 'text', 'maxlength="160" autocomplete="organization"')) \
        .replace('@@ASITE@@', field('a-site', '网站（选填）', 'text', 'maxlength="255" inputmode="url" placeholder="https://"')) \
        .replace('@@AUSE@@', textarea('a-use', '用途', '例如：CI 流水线每天自动开通 3 台 Mac mini 编译 iOS 应用，用完续费或到期释放', rows=4)) \
        .replace('@@ACONTACT@@', field('a-contact', '联系方式（选填）', 'text', 'maxlength="120" placeholder="微信号或 Telegram"', style='max-width: 460px')) \
        .replace('@@KEYFORM@@', keys_form).replace('@@HOOKS@@', hooks)
    billing = '''<form onSubmit="{{saveBill}}" style="margin-top: 56px; max-width: 560px; display: flex; flex-direction: column; gap: 18px">
<div>
<h2 style="font-size: 24px; font-weight: 600; line-height: 1.17">开票信息</h2>
<p style="margin-top: 8px; font-size: 14px; line-height: 1.43; color: #6e6e73">会印在之后开出的收据上，已经开出的收据不会改变。收据在「订单」里打开，可以打印或保存为 PDF。</p>
</div>
@@BNAME@@
@@BCOMP@@
@@BTAX@@
@@BADDR@@
<button type="submit" class="btn" disabled="{{billBusy}}" style="align-self: flex-start">保存开票信息</button>
<sc-if value="{{hasBillMsg}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 14px; line-height: 1.43; color: {{billInk}}">{{billMsg}}</p></sc-if>
</form>'''.replace('@@BNAME@@', field('bill-name', '姓名（选填）', 'text', 'maxlength="120" autocomplete="name"')) \
        .replace('@@BCOMP@@', field('bill-company', '公司名称（选填）', 'text', 'maxlength="160" autocomplete="organization"')) \
        .replace('@@BTAX@@', field('bill-tax', '税号（选填）', 'text', 'maxlength="64"')) \
        .replace('@@BADDR@@', textarea('bill-addr', '地址（选填）', ' ', rows=3))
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
<sc-if value="{{loadFailed}}"><p role="alert" style="margin-top: 16px">{{loadError}}</p><button type="button" class="btn2" onClick="{{retry}}">{{retryText}}</button></sc-if>
<sc-if value="{{showTabs}}" hint-placeholder-val="{{ true }}">
<div class="acct-tabs" style="display: flex; flex-wrap: wrap; gap: 0 36px; border-bottom: 1px solid #d2d2d7">
<sc-for list="{{tabs}}" as="t" hint-placeholder-count="6">
<button id="account-tab-{{t.index}}" type="button" aria-pressed="{{t.on}}" onClick="{{t.pick}}" style="min-height: 48px; padding: 0; background: none; border: 0; border-bottom: 2px solid {{t.line}}; margin-bottom: -1px; font-size: 17px; font-weight: {{t.weight}}; color: {{t.ink}}">{{t.name}}</button>
</sc-for>
</div>
</sc-if>
<sc-if value="{{ready}}" hint-placeholder-val="{{ true }}">
<sc-if value="{{showMac}}" hint-placeholder-val="{{ true }}">
@@DEVICES@@
</sc-if>
<sc-if value="{{showOrders}}" hint-placeholder-val="{{ false }}">
@@ORDERS@@
</sc-if>
<sc-if value="{{showWallet}}" hint-placeholder-val="{{ false }}">
@@WALLET@@
</sc-if>
<sc-if value="{{showTickets}}" hint-placeholder-val="{{ false }}">
@@TICKETS@@
</sc-if>
<sc-if value="{{showApi}}" hint-placeholder-val="{{ false }}">
@@API@@
</sc-if>
<sc-if value="{{showSettings}}" hint-placeholder-val="{{ false }}">
@@SETTINGS@@
@@BILLING@@
</sc-if>
</sc-if>
</main>'''.replace('@@W@@', W).replace('@@DEVICES@@', devices).replace('@@ORDERS@@', orders).replace('@@TICKETS@@', tickets).replace('@@SETTINGS@@', settings) \
        .replace('@@WALLET@@', wallet).replace('@@API@@', api).replace('@@BILLING@@', billing),
        footer('', [('我的设备', None)]),
    ])
    script = (TOOLS_DIR / 'acct_script.js').read_text(encoding='utf-8').replace('/*PRICES*/null', 'MacyunRT.prices(%s, this)' % json.dumps(prices.script_data()))
    return page('我的设备', body, script, height=1700)


def auth(kind):
    f = field
    captcha_slot = '<div data-auth-captcha hidden style="min-width: 0; text-align: center"></div>'
    code_row = lambda fid: '''<div class="ff-row">
%s
<button type="button" data-code-button onClick="{{sendCode}}" disabled="{{codeWait}}">{{codeBtn}}</button>
</div>''' % field(fid, '邮箱验证码', 'text', 'inputmode="numeric" autocomplete="one-time-code" maxlength="6" placeholder="6 位数字"', fit=True)
    msg = '''<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p></sc-if>
<sc-if value="{{hasInfo}}" hint-placeholder-val="{{ false }}"><p role="status" style="font-size: 14px; line-height: 1.43; color: #1d7a36">{{info}}</p></sc-if>'''
    if kind == 'login':
        form = '''<sc-if value="{{signIn}}" hint-placeholder-val="{{ true }}">
<form onSubmit="{{submit}}" style="margin-top: 40px; display: flex; flex-direction: column; gap: 18px">
@@EMAIL@@
@@PW@@
<sc-if value="{{otpOn}}" hint-placeholder-val="{{ false }}">
@@OTP@@
<p style="margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245">{{otpNote}}</p>
</sc-if>
<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px">
<div style="display: flex; align-items: center; gap: 10px; min-height: 44px">
<input id="login-keep" type="checkbox" checked style="width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3">
<label for="login-keep" style="font-size: 14px; color: #424245">在这台设备上保持登录</label>
</div>
<button type="button" onClick="{{toReset}}" disabled="{{authPending}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px">忘记密码？</button>
</div>
@@MSG@@
@@CAPTCHA@@
<button type="submit" class="btn lg" disabled="{{busy}}">{{submitText}}</button>
</form>
</sc-if>
<sc-if value="{{resetting}}" hint-placeholder-val="{{ false }}">
<form onSubmit="{{submitReset}}" style="margin-top: 40px; display: flex; flex-direction: column; gap: 18px">
<p style="font-size: 17px; line-height: 1.47; color: #424245">输入注册邮箱，我们会发一个验证码给你，用它设置新密码。</p>
@@EMAIL@@
@@CODE@@
@@NEWPW@@
<sc-if value="{{otpOn}}" hint-placeholder-val="{{ false }}">
@@ROTP@@
<p style="margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245">{{otpNote}}</p>
</sc-if>
@@MSG@@
@@CAPTCHA@@
<button type="submit" class="btn lg" disabled="{{busy}}">{{resetText}}</button>
<button type="button" onClick="{{toLogin}}" disabled="{{authPending}}" style="align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px">返回登录</button>
</form>
</sc-if>'''.replace('@@EMAIL@@', f('login-email', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"')) \
            .replace('@@PW@@', field('login-pw', '密码', '{{pwType}}', 'autocomplete="current-password"', inner='<button type="button" onClick="{{toggle}}" disabled="{{authPending}}">{{btn}}</button>')) \
            .replace('@@CODE@@', code_row('reset-code')).replace('@@NEWPW@@', f('reset-pw', '新密码', 'password', 'autocomplete="new-password" placeholder="至少 8 位，包含字母和数字"')).replace('@@MSG@@', msg) \
            .replace('@@OTP@@', f('login-otp', '两步验证码', 'text', 'inputmode="text" autocomplete="one-time-code" maxlength="12" placeholder="6 位数字或恢复码"')) \
            .replace('@@ROTP@@', f('reset-otp', '两步验证码', 'text', 'inputmode="text" autocomplete="one-time-code" maxlength="12" placeholder="6 位数字或恢复码"'))
        title, sub, foot = '{{title}}', '{{sub}}', '<!--k:auth_foot_login-->'
        script = (TOOLS_DIR / 'auth_script.js').read_text(encoding='utf-8').replace('/*KIND*/', "'login'")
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
@@CAPTCHA@@
<button type="submit" class="btn lg" disabled="{{busy}}">{{submitText}}</button>
</form>'''.replace('@@EMAIL@@', f('reg-email', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"')).replace('@@CODE@@', code_row('reg-code')) \
            .replace('@@PW@@', f('reg-pw', '设置密码', 'password', 'autocomplete="new-password" placeholder="至少 8 位，包含字母和数字"')).replace('@@PW2@@', f('reg-pw2', '确认密码', 'password', 'autocomplete="new-password"')).replace('@@MSG@@', msg)
        title, sub, foot = '创建账户。', '一个账户，管理你租用和托管的设备，以及所有订单。', '<!--k:auth_foot_register-->'
        script = (TOOLS_DIR / 'auth_script.js').read_text(encoding='utf-8').replace('/*KIND*/', "'register'")
        h = 1010
    form = form.replace('@@CAPTCHA@@', captcha_slot)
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
