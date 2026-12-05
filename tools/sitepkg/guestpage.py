# The order status page for purchases without an account (/order-status/?no=…): where a Mac or card order stands, and
# how to get it (sign up with the email given). The browser that placed the order follows it with its token; any other
# browser gets the explanation and the sign-up and sign-in buttons. Same building blocks as the order pages.
from .common import *
from .flow import CARD, ROW


def status():
    dd = lambda label, val: '<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">%s</dt><dd style="text-align: right">%s</dd></div>' % (label, val)
    link = 'font-size: 17px; display: inline-flex; align-items: center; min-height: 44px'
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
<sc-if value="{{showClaim}}" hint-placeholder-val="{{ true }}"><a class="btn" href="{{registerHref}}" onClick="{{remember}}">{{registerText}}</a><a href="{{loginHref}}" onClick="{{remember}}" style="@@LINK@@">{{loginText}}</a></sc-if>
<sc-if value="{{showPay}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{payNow}}" disabled="{{busy}}">{{payText}}</button></sc-if>
<sc-if value="{{showDev}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn2" onClick="{{devPay}}" disabled="{{busy}}">{{devText}}</button></sc-if>
<sc-if value="{{showCancel}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{cancel}}" disabled="{{busy}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{cancelText}}</button></sc-if>
<sc-if value="{{showAgain}}" hint-placeholder-val="{{ false }}"><a class="btn" href="{{againHref}}">重新下单</a></sc-if>
<a href="Support.dc.html" style="@@LINK@@">联系客服 ›</a>
</div>
<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p></sc-if>
<p style="margin-top: 16px; max-width: 640px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{foot}}</p>
</div>
<aside aria-labelledby="od" style="flex: 1 1 400px; min-width: 0; @@CARD@@">
<h2 id="od" style="font-size: 21px; font-weight: 600; line-height: 1.19">订单详情</h2>
<dl style="margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
<sc-if value="{{isMac}}" hint-placeholder-val="{{ true }}">
@@M1@@
@@M2@@
@@M3@@
@@M4@@
@@M5@@
<sc-if value="{{d.hasAi}}" hint-placeholder-val="{{ false }}">
@@M6@@
</sc-if>
</sc-if>
<sc-if value="{{isCard}}" hint-placeholder-val="{{ false }}">
@@C1@@
@@C2@@
@@C3@@
</sc-if>
@@E@@
@@P@@
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7"><dt style="font-size: 17px; font-weight: 600">{{amountLabel}}</dt><dd style="font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em">{{d.total}}</dd></div>
</dl>
<p style="margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73">{{d.cny}}</p>
</aside>
</div>
</sc-if>
<sc-if value="{{none}}" hint-placeholder-val="{{ false }}">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 12px 28px">
<a class="btn" href="{{registerHref}}">{{registerText}}</a><a href="{{loginHref}}" style="@@LINK@@">{{loginText}}</a>
<a href="Support.dc.html" style="@@LINK@@">联系客服 ›</a>
</div>
<p style="margin-top: 16px; max-width: 640px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{foot}}</p>
</sc-if>
<sc-if value="{{waiting}}" hint-placeholder-val="{{ false }}">
<p role="status" style="font-size: 17px; line-height: 1.47; color: #6e6e73">{{wait}}</p>
</sc-if>
</main>'''.replace('@@W@@', W).replace('@@CARD@@', CARD.replace('#fff', '#f5f5f7')).replace('@@LINK@@', link)
        .replace('@@M1@@', dd('机型', '{{d.product}}')).replace('@@M2@@', dd('处理器', '{{d.cores}}')).replace('@@M3@@', dd('内存', '{{d.mem}}'))
        .replace('@@M4@@', dd('存储', '{{d.ssd}}')).replace('@@M5@@', dd('租期', '{{d.term}}')).replace('@@M6@@', dd('AI 订阅', '{{d.ai}}'))
        .replace('@@C1@@', dd('商品', '{{d.product}}')).replace('@@C2@@', dd('规格', '{{d.label}}')).replace('@@C3@@', dd('单价 × 数量', '{{d.price}} × {{d.qty}}'))
        .replace('@@E@@', dd('提货邮箱', '{{d.email}}')).replace('@@P@@', dd('支付方式', '{{d.pay}}'))
        .replace('@@ROW@@', ROW.replace('#e8e8ed', '#d2d2d7')),
        footer('', [('订单状态', None)]),
    ])
    script = open(__file__.rsplit('/', 2)[0] + '/guestorder_script.js', encoding='utf-8').read()
    props = ('"status":{"editor":"enum","options":["delivered","preorder","unpaid","cancelled","none"],"default":"delivered","section":"Order status"},'
             '"kind":{"editor":"enum","options":["mac","card"],"default":"mac","section":"Order kind"}')
    return page('订单状态', body, script, props, 1100)
