# The shop for memberships and cards: the catalog (/cards/), one product with its options (/cards/<slug>/, served by the back end) and an
# order with its codes (/cards/order/?no=CD…). The back office defines the products (memberships, gift cards, anything
# delivered as a code), sold on their own without renting a Mac. The shop has its own navigation entry and a band on the
# home page (marketing.shop_band); what it is called comes from site.config.json "shop" (<!--k:shop_name-->).
# Same building blocks as the configurator and the order page; products come from the back end.
from .common import *
from .flow import CARD, GH, GUEST_HINT, ROW, T12, T17, TOOLS_DIR, group, grid_cards

PILL = 'flex: none; display: inline-flex; align-items: center; min-height: 24px; padding: 0 10px; border-radius: 980px; font-size: 12px; font-weight: 600'
MONO = "font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace"


def _script(name):
    return (TOOLS_DIR / name).read_text(encoding='utf-8')


def tiles(lst, count=3, bg='#f5f5f7'):
    """Product tiles, the same on the shop page and on the home page: brand and stock state, an optional label
    (new, popular …) the way apple.com sets "New" over a product name, the name, where it works, price and action."""
    return '''<div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(min(300px, 100%), 1fr)); gap: 20px; text-align: left">
<sc-for list="{{@@LIST@@}}" as="p" hint-placeholder-count="@@N@@">
<a href="{{p.href}}" style="display: flex; flex-direction: column; gap: 6px; min-height: 236px; padding: 26px 28px; border-radius: 18px; background: @@BG@@; color: #1d1d1f; box-sizing: border-box">
<span style="display: flex; align-items: center; justify-content: space-between; gap: 12px"><span style="font-size: 14px; font-weight: 600; color: #6e6e73">{{p.brand}}</span><span style="@@PILL@@; background: {{p.bg}}; color: {{p.ink}}">{{p.state}}</span></span>
<span style="margin-top: 8px; min-height: 16px; font-size: 12px; font-weight: 600; line-height: 1.33; color: #b64400">{{p.badge}}</span>
<span style="font-size: 21px; font-weight: 600; line-height: 1.19">{{p.name}}</span>
<span style="font-size: 14px; line-height: 1.43; color: #6e6e73">{{p.region}}</span>
<span style="margin-top: auto; padding-top: 20px; display: flex; align-items: baseline; justify-content: space-between; gap: 12px"><span style="font-size: 17px; font-weight: 600; font-variant-numeric: tabular-nums">{{p.from}}</span><span style="font-size: 14px; color: #0066cc">{{p.cta}}</span></span>
</a>
</sc-for>
</div>'''.replace('@@LIST@@', lst).replace('@@N@@', str(count)).replace('@@BG@@', bg).replace('@@PILL@@', PILL)





def _plan_comparison():
    """Claude's own prices and usage, one card per plan (the way apple.com compares models), in a grey panel."""
    label = 'font-size: 14px; line-height: 1.43; color: #6e6e73'
    value = 'margin-top: 2px; font-size: 17px; line-height: 1.47; color: #1d1d1f'
    plans = []
    for plan in ('Pro', 'Max', 'Ultra'):
        key = plan.lower()
        plans.append(f'''<li style="background: #fff; border-radius: 18px; padding: clamp(22px, 3vw, 28px)">
<h4 style="font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.14">{plan}</h4>
<dl style="margin-top: 18px; display: grid; gap: 14px">
<div><dt style="{label}"><!--k:cards_guide_monthly_price--></dt><dd style="{value}"><!--k:cards_guide_{key}_price--></dd></div>
<div><dt style="{label}"><!--k:cards_guide_usage--></dt><dd style="{value}"><!--k:cards_guide_{key}_usage--></dd></div>
</dl>
</li>''')
    return f'''<div style="margin-top: 52px; background: #f5f5f7; border-radius: 28px; padding: clamp(28px, 4vw, 44px)">
<h3 id="cards-plan-comparison" style="font-size: 24px; font-weight: 600; line-height: 1.17"><!--k:cards_guide_price--></h3>
<p style="margin-top: 10px; max-width: 760px; {BODY}"><!--k:cards_guide_price_body--></p>
<ul aria-labelledby="cards-plan-comparison" style="margin-top: 28px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr)); gap: 16px">
{chr(10).join(plans)}
</ul>
<a href="https://claude.com/pricing" style="display: inline-block; margin-top: 24px; color: #0066cc"><!--k:cards_guide_price_link--></a>
</div>'''


def catalog():
    """The shop's landing page (/cards/): the products by category (Claude memberships, Claude accounts, other), a
    buying guide and the steps. The live site serves this page from the back end with the products already in it
    (backend/app/shop_pages.py); this build is its template and the fallback."""
    sections = []
    for category in ('membership', 'gift_card', 'other'):
        # a category with nothing on sale is left out (heading and local link), so the page never shows an empty shelf
        sections.append('''<sc-if value="{{show.%s}}" hint-placeholder-val="{{ true }}"><section aria-labelledby="cards-%s">
<h2 id="cards-%s" style="scroll-margin-top: 72px; margin-bottom: 20px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.14"><!--k:cards_category_%s--></h2>
%s
</section></sc-if>''' % (category, category, category, category, tiles('categories.' + category, 2)))
    sections.append('''<sc-if value="{{allEmpty}}" hint-placeholder-val="{{ false }}"><p style="color: #6e6e73; %s">{{emptyLabel}}</p></sc-if>''' % LEAD)
    guide_topics = [
        ('plans', 'plans', ''),
        ('code', 'code', 'https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan'),
        ('limits', 'limits_title', 'https://claude.ai/settings/usage'),
        ('activate', 'activate_title', ''),
        ('renewal', 'renewal_title', ''),
        ('accounts', 'accounts', ''),
    ]
    guide_entries = []
    for topic, title_key, source in guide_topics:
        source_link = (
            f'<a href="{source}" style="align-self: flex-start; margin-top: auto; padding-top: 16px; color: #0066cc">'
            f'<!--k:cards_guide_{topic}_link--></a>' if source else ''
        )
        guide_entries.append(f'''<div style="display: flex; flex-direction: column; background: #f5f5f7; border-radius: 28px; padding: clamp(28px, 4vw, 40px)">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17"><!--k:cards_guide_{title_key}--></h3>
<p style="margin-top: 10px; {BODY}"><!--k:cards_guide_{topic}_body--></p>
{source_link}
</div>''')
    body = '\n\n'.join([
        NAV,
        page_head('', '<!--k:cards_title-->', '<!--k:cards_subtitle-->'),
        f'''<nav aria-label="<!--k:shop_name-->" style="{W}; display: flex; flex-wrap: wrap; gap: 0 24px; margin-top: 12px">
<sc-if value="{{{{show.membership}}}}" hint-placeholder-val="{{{{ true }}}}"><a href="#cards-membership" style="padding-block: 10px; color: #0066cc"><!--k:cards_category_membership--></a></sc-if>
<sc-if value="{{{{show.gift_card}}}}" hint-placeholder-val="{{{{ true }}}}"><a href="#cards-gift_card" style="padding-block: 10px; color: #0066cc"><!--k:cards_category_gift_card--></a></sc-if>
<a href="#cards-buying-guide" style="padding-block: 10px; color: #0066cc"><!--k:cards_guide_title--></a>
</nav>''',
        '''<main style="%s; display: grid; gap: 40px; padding-top: 28px; padding-bottom: 72px">
<sc-if value="{{waiting}}" hint-placeholder-val="{{ false }}"><p role="status" style="padding: 12px 0; %s">{{wait}}</p></sc-if>
%s
</main>''' % (W, LEAD, '\n'.join(sections)),
        '''<section aria-labelledby="cards-buying-guide" style="padding: 32px 0 104px">
<div style="%s">
<h2 id="cards-buying-guide" style="scroll-margin-top: 72px; %s"><!--k:cards_guide_title--></h2>
%s
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%%), 1fr)); gap: 20px; margin-top: 20px">
%s
</div>
</div>
</section>''' % (W, H2, _plan_comparison(), '\n'.join(guide_entries)),
        steps_section('购买流程', [
            ('选择商品', '选好规格和数量，确认适用范围与发货时间。'),
            ('付款', '填写邮箱，选择可用的支付方式并完成付款。'),
            ('查看兑换码', '收到发货通知后，用下单邮箱注册或登录，在订单页查看兑换码。'),
        ]),
        faq_block('常见问题。', '#fff'),
        footer('本页商品由 MacYun 销售。MacYun 是独立商家，不是任何品牌的官方销售渠道；品牌名称和商标归各自所有者所有，例如 Claude 是 Anthropic 的商标。购买前请确认商品的适用范围与你的账户一致。', [('<!--k:shop_name-->', None)]),
    ])
    return page('Claude 代开', body, _script('cards_script.js'), '', 4200)


def buy():
    """One product's own page (/cards/<slug>/): name, selling points, options, quantity, payment and the order summary,
    then the description, how to redeem, notes, questions and answers, and more products. The live site serves it from
    the back end with the product already in it (backend/app/shop_pages.py); this build is its template."""
    summary = '''<aside aria-labelledby="sum-h" style="flex: 1 1 360px; min-width: 0; position: sticky; top: 72px; @@CARD@@">
<h2 id="sum-h" style="font-size: 21px; font-weight: 600; line-height: 1.19">订单摘要</h2>
<dl style="margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">商品</dt><dd style="text-align: right">{{sum.name}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">规格</dt><dd style="text-align: right">{{sum.label}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">单价 × 数量</dt><dd style="text-align: right">{{sum.price}} × {{sum.qty}}</dd></div>
<div style="@@ROW@@"><dt style="flex: none; color: #6e6e73">发货</dt><dd style="text-align: right; color: {{sum.shipInk}}">{{sum.ship}}</dd></div>
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7"><dt style="font-size: 17px; font-weight: 600">应付合计</dt><dd style="font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em">{{sum.total}}</dd></div>
</dl>
<p style="margin-top: 4px; text-align: right; @@T12@@; color: #6e6e73">{{sum.payLine}}</p>
<div style="margin-top: 24px; display: flex; align-items: flex-start; gap: 10px">
<input id="agree" type="checkbox" style="width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3">
<label for="agree" style="font-size: 12px; line-height: 1.67; color: #424245"><!--k:agree_cards--></label>
</div>
<button type="button" class="btn lg" onClick="{{submit}}" disabled="{{busy}}" style="margin-top: 20px; width: 100%">{{submitText}}</button>
<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}">
<p role="alert" style="margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p>
</sc-if>
<p style="margin-top: 16px; @@T12@@; line-height: 1.5; color: #6e6e73">兑换码只显示在订单页，不会通过邮件发送。点「显示兑换码」即视为已交付，之后不支持无理由退款。</p>
<p style="margin-top: 14px; padding-top: 14px; border-top: 1px solid #e8e8ed; @@T12@@; line-height: 1.5; color: #6e6e73"><!--k:login_hint--></p>
</aside>'''.replace('@@CARD@@', CARD.replace('#fff', '#f5f5f7')).replace('@@ROW@@', ROW.replace('#e8e8ed', '#d2d2d7')).replace('@@T12@@', T12)

    qty = '''<div style="margin-top: 18px; display: inline-flex; align-items: center; gap: 4px; padding: 6px; border-radius: 12px; box-shadow: 0 0 0 1px #86868b inset">
<button type="button" onClick="{{less}}" disabled="{{lessOff}}" aria-label="减少一份" style="width: 44px; height: 44px; border: 0; border-radius: 8px; background: #f5f5f7; color: #1d1d1f; font-size: 22px; line-height: 1">−</button>
<output aria-live="polite" style="min-width: 64px; text-align: center; @@T17@@; font-variant-numeric: tabular-nums">{{qty}}</output>
<button type="button" onClick="{{more}}" disabled="{{moreOff}}" aria-label="增加一份" style="width: 44px; height: 44px; border: 0; border-radius: 8px; background: #f5f5f7; color: #1d1d1f; font-size: 22px; line-height: 1">+</button>
</div>
<p style="margin-top: 10px; @@T12@@; color: #6e6e73">{{qtyHint}}</p>'''.replace('@@T17@@', T17).replace('@@T12@@', T12)

    guest = '''<div style="margin-top: 18px; display: flex; flex-wrap: wrap; gap: 16px">
@@MAIL@@
@@IM@@
<p style="@@HINT@@">付款后我们会发邮件到这个邮箱，用它注册（已有账户直接登录）就能查看兑换码。兑换码不会通过邮件发送。</p>
</div>'''.replace('@@MAIL@@', field('gmail', '邮箱', 'email', 'autocomplete="email" placeholder="name@example.com"', style='flex: 1 1 220px')).replace(
        '@@IM@@', field('gim', '微信号或 Telegram', 'text', 'placeholder="方便我们及时联系你"', style='flex: 1 1 220px')).replace('@@HINT@@', GUEST_HINT)

    options = '\n'.join([
        group('g-value', '规格。', '选一个。', grid_cards('values', 4, cols=2, disabled=True)),
        group('g-qty', '数量。', '一单买几份。', qty),
        group('g-pay', '支付方式。', '选一种你常用的。', grid_cards('pays', 3, cols=2, disabled=True, h=76)),
        '<sc-if value="{{guestMode}}" hint-placeholder-val="{{ false }}">\n%s\n</sc-if>' % group('g-mail', '邮箱。', '不用注册也能买。', guest),
    ])
    body = '\n\n'.join([
        NAV,
        '''<header style="@@W@@; padding-top: 64px">
<p style="font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73">{{brand}}</p>
<h1 style="margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08">{{title}}</h1>
<sc-if value="{{hasRegion}}" hint-placeholder-val="{{ true }}"><p style="margin-top: 14px; font-size: 17px; font-weight: 600; line-height: 1.24; color: #b64400">{{region}}</p></sc-if>
<sc-if value="{{hasIntro}}" hint-placeholder-val="{{ true }}"><p style="margin-top: 10px; max-width: 720px; @@LEAD@@">{{intro}}</p></sc-if>
<sc-if value="{{hasHighlights}}" hint-placeholder-val="{{ true }}">
<ul aria-label="{{hlLabel}}" style="margin-top: 28px; max-width: 980px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 12px 32px">
<sc-for list="{{highlights}}" as="h" hint-placeholder-count="3">
<li style="display: flex; align-items: flex-start; gap: 10px; font-size: 17px; line-height: 1.47; color: #1d1d1f"><svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1d7a36" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex: none; margin-top: 2px"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg><span>{{h.text}}</span></li>
</sc-for>
</ul>
</sc-if>
</header>'''.replace('@@W@@', W).replace('@@LEAD@@', LEAD),
        '''<main style="@@W@@; padding-top: 48px; padding-bottom: 104px">
<sc-if value="{{waiting}}" hint-placeholder-val="{{ false }}"><p role="status" style="@@LEAD@@">{{wait}} <a href="Cards.dc.html">{{back}}</a></p></sc-if>
<sc-if value="{{showOfferList}}" hint-placeholder-val="{{ false }}">
<h2 style="font-size: 24px; font-weight: 600">规格。</h2>
<dl style="max-width: 680px; margin: 16px 0">
<sc-for list="{{offerList}}" as="offer">
<div style="display: flex; justify-content: space-between; gap: 16px; padding: 12px 0; border-bottom: 1px solid #d2d2d7">
<dt>{{offer.label}}</dt><dd>{{offer.price}} · {{offer.stock}}</dd>
</div>
</sc-for>
</dl>
</sc-if>
<sc-if value="{{ready}}" hint-placeholder-val="{{ true }}">
<div style="display: flex; flex-wrap: wrap; align-items: flex-start; gap: 48px 64px">
<div style="flex: 999 1 440px; min-width: 0; display: flex; flex-direction: column; gap: 56px">
@@OPTIONS@@
</div>
@@SUMMARY@@
</div>
</sc-if>
</main>'''.replace('@@W@@', W).replace('@@LEAD@@', LEAD).replace('@@OPTIONS@@', options).replace('@@SUMMARY@@', summary),
        '''<sc-if value="{{hasBody}}" hint-placeholder-val="{{ true }}">
<section aria-labelledby="about-h" style="padding-bottom: 104px">
<div style="@@W@@">
<div style="padding-top: 72px; border-top: 1px solid #d2d2d7">
<h2 id="about-h" style="@@H2@@">商品介绍。</h2>
<div class="prose" style="margin-top: 32px; max-width: 760px">{{{body}}}</div>
</div>
</div>
</section>
</sc-if>'''.replace('@@W@@', W).replace('@@H2@@', H2),
        '''<sc-if value="{{hasHowto}}" hint-placeholder-val="{{ true }}">
<section aria-labelledby="howto-h" style="background: #f5f5f7; padding: 88px 0 104px">
<div style="@@W@@">
<h2 id="howto-h" style="@@H2@@">怎样使用。</h2>
<ol style="margin-top: 40px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr)); gap: 20px">
<sc-for list="{{howto}}" as="h" hint-placeholder-count="3">
<li style="background: #fff; border-radius: 28px; padding: 36px 36px 40px">
<p style="font-size: 40px; font-weight: 600; letter-spacing: -0.02em; line-height: 1; color: #86868b">{{h.n}}</p>
<p style="margin-top: 20px; @@BODY@@; color: #1d1d1f">{{h.text}}</p>
</li>
</sc-for>
</ol>
</div>
</section>
</sc-if>'''.replace('@@W@@', W).replace('@@H2@@', H2).replace('@@BODY@@', BODY),
        '''<sc-if value="{{hasNotes}}" hint-placeholder-val="{{ true }}">
<section aria-labelledby="notes-h" style="padding: 104px 0">
<div style="@@W@@">
<h2 id="notes-h" style="@@H2@@">购买须知。</h2>
<ul style="margin-top: 40px; max-width: 820px; list-style: none; border-top: 1px solid #d2d2d7">
<sc-for list="{{notes}}" as="n" hint-placeholder-count="3">
<li style="display: flex; gap: 14px; padding: 18px 0; border-bottom: 1px solid #d2d2d7; font-size: 17px; line-height: 1.47; color: #1d1d1f"><span aria-hidden="true" style="flex: none; width: 6px; height: 6px; margin-top: 10px; border-radius: 50%; background: #86868b"></span><span>{{n.text}}</span></li>
</sc-for>
</ul>
</div>
</section>
</sc-if>'''.replace('@@W@@', W).replace('@@H2@@', H2),
        '<sc-if value="{{hasFaq}}" hint-placeholder-val="{{ true }}">\n%s\n</sc-if>' % faq_block('常见问题。', '#f5f5f7'),
        '''<sc-if value="{{hasRelated}}" hint-placeholder-val="{{ true }}">
<section aria-labelledby="more-h" style="padding: 104px 0">
<div style="@@W@@">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 12px 24px">
<h2 id="more-h" style="@@H2@@">更多商品。</h2>
<a href="Cards.dc.html" style="font-size: 17px">查看全部商品 ›</a>
</div>
<div style="margin-top: 40px">
@@TILES@@
</div>
</div>
</section>
</sc-if>'''.replace('@@W@@', W).replace('@@H2@@', H2).replace('@@TILES@@', tiles('related', 3)),
        footer('', [('<!--k:shop_name-->', 'Cards.dc.html'), ('{{title}}', None)]),
    ])
    props = '"stock":{"editor":"enum","options":["in","pre"],"default":"in","section":"Sample stock"}'
    return page('商品', body, _script('cardbuy_script.js'), props, 3400)


def order():
    """A card order: its progress, payment, and the codes once delivered."""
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
<sc-if value="{{showCodes}}" hint-placeholder-val="{{ true }}">
<section aria-labelledby="codes-h" style="margin-bottom: 40px; @@PANEL@@">
<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px">
<h2 id="codes-h" style="font-size: 24px; font-weight: 600; line-height: 1.17">兑换码</h2>
<div style="display: flex; flex-wrap: wrap; gap: 0 20px">
<button type="button" onClick="{{copyAll}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{copyAllText}}</button>
<button type="button" onClick="{{download}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{downloadText}}</button>
</div>
</div>
<ol style="margin-top: 12px; list-style: none">
<sc-for list="{{codes}}" as="c" hint-placeholder-count="2">
<li style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 16px; min-height: 60px; border-top: 1px solid #d2d2d7">
<span style="display: flex; align-items: baseline; gap: 14px; min-width: 0"><span style="flex: none; font-size: 14px; color: #86868b; font-variant-numeric: tabular-nums">{{c.n}}</span><span style="@@MONO@@; font-size: 17px; line-height: 1.4; color: #1d1d1f; word-break: break-all; user-select: all">{{c.code}}</span></span>
<button type="button" onClick="{{c.copy}}" style="min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px">{{c.copyText}}</button>
</li>
</sc-for>
</ol>
<p style="margin-top: 14px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{codesNote}}</p>
</section>
</sc-if>
<sc-if value="{{showReveal}}" hint-placeholder-val="{{ false }}">
<section aria-labelledby="reveal-h" style="margin-bottom: 40px; @@PANEL@@">
<h2 id="reveal-h" style="font-size: 24px; font-weight: 600; line-height: 1.17">兑换码已经准备好。</h2>
<p style="margin-top: 8px; max-width: 560px; font-size: 17px; line-height: 1.47; color: #424245">兑换码只显示给你本人。点「显示兑换码」即视为已交付，之后不支持无理由退款；还没打算使用的话，可以晚些再来看。</p>
<button type="button" class="btn" onClick="{{reveal}}" disabled="{{busy}}" style="margin-top: 18px">{{revealText}}</button>
</section>
</sc-if>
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
<sc-if value="{{showPay}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{payNow}}" disabled="{{busy}}">{{payText}}</button></sc-if>
<sc-if value="{{showDev}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn2" onClick="{{devPay}}" disabled="{{busy}}">{{devText}}</button></sc-if>
<sc-if value="{{showCancel}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{cancel}}" disabled="{{busy}}" style="min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px">{{cancelText}}</button></sc-if>
<sc-if value="{{showAgain}}" hint-placeholder-val="{{ false }}"><a class="btn" href="{{againHref}}">再买一次</a></sc-if>
<a href="Support.dc.html" style="font-size: 17px; display: inline-flex; align-items: center; min-height: 44px">联系客服 ›</a>
</div>
<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e">{{err}}</p></sc-if>
<p style="margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73">{{foot}}</p>
</div>
<aside aria-labelledby="od" style="flex: 1 1 360px; min-width: 0; @@CARD@@">
<h2 id="od" style="font-size: 21px; font-weight: 600; line-height: 1.19">订单详情</h2>
<dl style="margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums">
@@D1@@
@@D2@@
@@D3@@
@@D4@@
<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7"><dt style="font-size: 17px; font-weight: 600">{{amountLabel}}</dt><dd style="font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em">{{d.total}}</dd></div>
</dl>
<p style="margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73">{{d.cny}}</p>
</aside>
</div>
</sc-if>
<sc-if value="{{waiting}}" hint-placeholder-val="{{ false }}">
<p role="status" style="font-size: 17px; line-height: 1.47; color: #6e6e73">{{wait}}</p>
</sc-if>
</main>'''.replace('@@W@@', W).replace('@@CARD@@', CARD.replace('#fff', '#f5f5f7')).replace('@@MONO@@', MONO)
        .replace('@@PANEL@@', 'background: #f5f5f7; border-radius: 18px; padding: 28px 32px 30px; box-sizing: border-box')
        .replace('@@D1@@', dd('商品', '{{d.product}}')).replace('@@D2@@', dd('规格', '{{d.label}}')).replace('@@D3@@', dd('单价 × 数量', '{{d.price}} × {{d.qty}}'))
        .replace('@@D4@@', dd('支付方式', '{{d.pay}}')).replace('@@ROW@@', ROW.replace('#e8e8ed', '#d2d2d7')),
        footer('', [('<!--k:shop_name-->', 'Cards.dc.html'), ('订单详情', None)]),
    ])
    props = '"status":{"editor":"enum","options":["delivered","preorder","unpaid","cancelled"],"default":"delivered","section":"Order status"}'
    return page('订单详情', body, _script('cardorder_script.js'), props, 1300)
