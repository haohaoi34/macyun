from .common import *
from .prices import src, chip_from, model_from, hosting as host_price

PILLS = 'margin-top: 22px; display: flex; flex-wrap: wrap; justify-content: center; gap: 12px 14px'


def promo(name, tagline, more_href, rent_href, photo_label, photo_size, dark=False, rent='租用', more='进一步了解', hint='实拍照片位置 · 建议 {size}', slot=''):
    """Full-width promo band on the home page: one product, one line, two actions that open real pages."""
    bg, ink, tone = ('#000', '#f5f5f7', 'dark') if dark else ('#f5f5f7', '#1d1d1f', 'white')
    second = ('<a class="btn2%s" href="%s" aria-label="%s %s">%s</a>' % (' dk' if dark else '', rent_href, rent, name, rent)) if rent_href else ''
    return '''<section style="background: %s; color: %s; padding: 60px 0 0; text-align: center">
<div style="%s">
<h2 style="font-size: clamp(40px, 4.6vw, 56px); font-weight: 600; letter-spacing: -0.01em; line-height: 1.07">%s</h2>
<p data-heading-phrases style="margin-top: 8px; font-size: clamp(21px, 2.2vw, 28px); line-height: 1.2; text-wrap: balance">%s</p>
<div style="%s">
<a class="btn" href="%s" aria-label="%s %s">%s</a>
%s
</div>
<div style="margin-top: 44px; padding-bottom: 60px">%s</div>
</div>
</section>''' % (bg, ink, W, name, tagline, PILLS, more_href, more, name, more, second, photo(photo_label, photo_size, 380, tone, hint=hint, slot=slot))


def tile(name, tagline, links, extra='', dark=False):
    bg, ink, sub = ('#000', '#f5f5f7', '#a1a1a6') if dark else ('#f5f5f7', '#1d1d1f', '#6e6e73')
    return '''<section style="background: %s; color: %s; padding: 52px 32px 40px; text-align: center; display: flex; flex-direction: column; min-height: 440px; box-sizing: border-box">
<h2 data-heading-phrases style="font-size: clamp(32px, 3.2vw, 40px); font-weight: 600; letter-spacing: -0.01em; line-height: 1.1">%s</h2>
<p data-heading-phrases style="margin: 8px auto 0; max-width: 420px; font-size: 21px; line-height: 1.24; color: %s; text-wrap: balance">%s</p>
<div style="%s">%s</div>
<div style="margin-top: 36px; flex: 1; display: flex; flex-direction: column; justify-content: flex-end">%s</div>
</section>''' % (bg, ink, name, sub, tagline, PILLS, links, extra)


def shop_band():
    """Home page band for the memberships and cards sold on their own (the shop at /cards/), named like the shop
    (site.config.json "shop"). Laid out like the Mac bands: name, one line, actions. Under them up to three products
    (home_script.js loads the ones marked "show on the home page" in the back office, whatever their brand) and three
    facts that are in the page's HTML either way. The second action, adding a membership to a Mac rental, is offered
    only when the shop sells AI memberships, which the configurator also offers."""
    from .cards import tiles
    from .l10n import SHOP
    second = '\n<a class="btn2" href="Order.dc.html">租 Mac 时一起开通</a>' if SHOP in ('ai', 'claude') else ''
    fact = '<li><p style="font-size: 17px; font-weight: 600; line-height: 1.24">%s</p><p style="margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73; text-wrap: balance">%s</p></li>'
    facts = ''.join(fact % f for f in [
        ('付款后自动发货', '有现货的，付款后立即发货。'),
        ('没货也能先下单', '到货后按付款先后发货，并发邮件提醒你。'),
        ('不用注册也能买', '只填邮箱，之后用它注册就能查看订单。'),
    ])
    return '''<section aria-labelledby="shop-h" style="background: #fff; color: #1d1d1f; padding: 60px 0 64px; text-align: center">
<div style="%s">
<p class="new-tag" style="font-size: 17px; font-weight: 600; line-height: 1.24; color: #b64400">新</p>
<h2 id="shop-h" style="margin-top: 4px; font-size: clamp(40px, 4.6vw, 56px); font-weight: 600; letter-spacing: -0.01em; line-height: 1.07"><!--k:shop_name--></h2>
<p style="margin-top: 8px; font-size: clamp(21px, 2.2vw, 28px); line-height: 1.2; text-wrap: balance">不用租 Mac，也能单独购买。</p>
<div style="%s">
<a class="btn" href="Cards.dc.html">选购</a>%s
</div>
<sc-if value="{{hasPlans}}" hint-placeholder-val="{{ true }}">
<div style="margin-top: 44px">
%s
</div>
</sc-if>
<ul style="margin: 44px auto 0; max-width: 940px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%%), 1fr)); gap: 24px 32px">%s</ul>
</div>
</section>''' % (W, PILLS, second, tiles('plans', 3), facts)


def home():
    from .i18n import T
    from .cards import _script
    t = T['zh-CN']
    chips = lambda names: ''.join('<li style="min-height: 44px; padding: 0 20px; border: 1px solid #86868b; border-radius: 980px; display: inline-flex; align-items: center; font-size: 17px; font-weight: 600">%s</li>' % n for n in names)
    row = 'display: flex; justify-content: space-between; gap: 16px; padding: 16px 0; border-top: 1px solid #d2d2d7'
    net = '''<dl style="margin: 0 auto; width: 100%%; max-width: 440px; text-align: left; font-size: 17px; line-height: 1.47">
<div style="%s"><dt style="color: #6e6e73">%s</dt><dd style="font-weight: 600; text-align: right">%s</dd></div>
<div style="%s"><dt style="color: #6e6e73">%s</dt><dd style="font-weight: 600; text-align: right">%s</dd></div>
<div style="%s; border-bottom: 1px solid #d2d2d7"><dt style="color: #6e6e73">%s</dt><dd style="font-weight: 600; text-align: right">%s</dd></div>
</dl>''' % (row, t['net_k1'], t['net_v1'], row, t['net_k2'], t['net_v2'], row, t['net_k3'], t['net_v3'])
    ai = '<ul style="list-style: none; display: flex; flex-wrap: wrap; justify-content: center; gap: 10px">%s</ul>' % chips(['ChatGPT', 'Claude', 'Gemini'])
    kw = dict(more=t['more'], hint=t['ph_hint'])
    intro = '''<section style="padding: 30px 0 28px; text-align: center">
<div style="%s">
<h1 style="font-size: clamp(21px, 2.2vw, 28px); font-weight: 600; line-height: 1.14; text-wrap: balance">%s</h1>
<p style="margin: 8px auto 0; max-width: 760px; font-size: 17px; line-height: 1.47; color: #6e6e73; text-wrap: balance">%s</p>
</div>
</section>''' % (W, t['h1'], t['h1_sub'])
    body = '\n\n'.join([
        nav(),
        intro,
        promo('Mac mini', t['mini_tag'], 'MacMini.dc.html', 'Order.dc.html', t['ph_mini'], '2400×900', rent=t['rent'], slot='home-mac-mini', **kw),
        '<div style="height: 12px"></div>',
        promo('Mac Studio', t['studio_tag'], 'MacStudio.dc.html', 'OrderStudio.dc.html', t['ph_studio'], '2400×900', dark=True, rent=t['rent'], slot='home-mac-studio', **kw),
        shop_band(),
        promo(t['nav_hosting'], t['hosting_tag'], 'Hosting.dc.html', 'HostingApply.dc.html', t['ph_dc'], '2400×900', rent=t['apply'], slot='home-datacenter', **kw),
        '<div style="padding: 12px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%), 1fr)); gap: 12px">\n' + '\n'.join([
            tile(t['net_title'], t['net_tag'], '<a class="btn" href="Support.dc.html" aria-label="%s %s">%s</a>' % (t['more'], t['net_title'], t['more']), net),
            tile(t['ai_title'], t['ai_tag'], '<a class="btn" href="Order.dc.html" aria-label="%s %s">%s</a>' % (t['configure'], t['ai_title'], t['configure']), ai),
        ]) + '\n</div>',
        footer(t['f_note']),
    ])
    return page('首页', body, _script('home_script.js'), '', 3800)


def spec_card(title, rows, price, href, cta='选配这款'):
    lis = ''.join('<div style="display: flex; justify-content: space-between; gap: 16px; padding: 13px 0; border-top: 1px solid #d2d2d7"><dt style="flex: none; color: #6e6e73">%s</dt><dd style="text-align: right">%s</dd></div>' % r for r in rows)
    return '''<article style="background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<dl style="margin-top: 20px; font-size: 14px; line-height: 1.43; flex: 1">%s</dl>
<p style="margin-top: 22px; padding-top: 20px; border-top: 1px solid #d2d2d7; font-size: 14px; color: #6e6e73; font-variant-numeric: tabular-nums">%s</p>
<a href="%s" style="margin-top: 6px; font-size: 17px; display: inline-flex; align-items: center; min-height: 44px">%s ›</a>
</article>''' % (title, lis, price_from(price), href, cta)


SERVICE_TILES = [
    ('bolt', '电费、网络，全含。', '月租就是全部费用。机器全天在线，供电和宽带都不用你操心。'),
    ('key', '完整的管理员权限。', '拿到的是管理员账户。系统设置、开发环境、要装的软件，全部由你决定。'),
    ('wrench', '有人替你运维。', '断电恢复、死机重启、硬件故障换机，都由我们处理。'),
    ('calendar', '租期灵活。', '月付、季付、年付都可以。租得越久，折合月价越低。'),
]


def services_section():
    tiles = ''.join('''<div style="%s">
%s
<h3 style="margin-top: 30px; font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 10px; %s">%s</p>
</div>
''' % (TILE, icon(i), t, BODY, d) for i, t, d in SERVICE_TILES)
    return '''<section style="background: #f5f5f7; padding: 104px 0">
<div style="%s">
<h2 data-heading-phrases style="%s">租下的，是一整套省心。</h2>
<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%%), 1fr)); gap: 20px">
%s</div>
</div>
</section>''' % (W, H2, tiles)


def ai_section(order_href):
    chip = 'min-height: 44px; padding: 0 20px; border: 1px solid #86868b; border-radius: 980px; display: inline-flex; align-items: center; font-size: 17px; font-weight: 600'
    return '''<section style="padding: 104px 0">
<div style="%s; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 32px 56px">
<div style="flex: 1 1 420px">
<p style="font-size: 21px; font-weight: 600; line-height: 1.19; color: #6e6e73">加购服务</p>
<h2 style="margin-top: 8px; %s">AI 订阅，一起开通。</h2>
<p style="margin-top: 14px; max-width: 520px; %s">选配时可以加购 ChatGPT、Claude、Gemini 的官方订阅，由我们直接在你的机器上开通。担心账号被封，还可以加购封号包赔。</p>
<p style="margin-top: 10px; display: flex; flex-wrap: wrap; gap: 0 28px; font-size: 21px"><a href="%s" style="display: inline-flex; align-items: center; min-height: 44px">去选配 ›</a><a href="Cards.dc.html" style="display: inline-flex; align-items: center; min-height: 44px">不租 Mac，单独购买 ›</a></p>
</div>
<ul aria-label="可加购的 AI 订阅" style="flex: 0 1 auto; list-style: none; display: flex; flex-wrap: wrap; gap: 10px">
<li style="%s">ChatGPT</li><li style="%s">Claude</li><li style="%s">Gemini</li>
</ul>
</div>
</section>''' % (W, H2, LEAD, order_href, chip, chip, chip)


RENT_STEPS = [
    ('选配置，在线付款', '选好处理器、内存、存储和租期，用支付宝或 USDT 付款，也可以从账户余额扣款。'),
    ('自动开通', '有现货的配置，付款后系统立即分配机器并开通；暂时没有现货的转为预定，72 小时内为你开通。'),
    ('收到连接信息', 'IP 地址、SSH 账号，以及 UU 远程和向日葵的连接信息，随时在「我的设备」里查看。'),
]


def product(title, name, eyebrow, tagline, sub, price, order_href, hero_label, statement, cards_title, cards_sub, cards, subject='机器'):
    hero = '''<section style="padding: 72px 0 0; text-align: center">
<div style="%s">
<h1><span style="display: block; font-size: 24px; font-weight: 600; line-height: 1.17">%s</span>
<span data-heading-phrases style="display: block; margin-top: 10px; font-size: clamp(44px, 6.2vw, 88px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.06; text-wrap: balance">%s</span></h1>
<p style="max-width: 760px; margin: 20px auto 0; font-size: clamp(19px, 1.9vw, 24px); line-height: 1.33; text-wrap: balance">%s</p>
<div style="%s">
<a class="btn" href="%s">租用</a>
<a class="btn2" href="Support.dc.html">咨询客服</a>
</div>
<p style="margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73">%s/月起，电费与网络全含</p>
<div style="margin-top: 56px; padding-bottom: 96px">%s</div>
</div>
</section>''' % (W, eyebrow, tagline, sub, PILLS.replace('22px', '28px', 1), order_href, price, photo(hero_label, '2400×1000', 440, slot=name.lower().replace(' ', '-') + '-hero'))
    stmt = '''<section style="background: #000; padding: 128px 0">
<div style="%s">
<p style="max-width: 980px; font-size: clamp(28px, 3.4vw, 48px); font-weight: 600; letter-spacing: -0.01em; line-height: 1.2; color: #86868b; text-wrap: pretty">%s</p>
</div>
</section>''' % (W, statement)
    config = '''<section style="padding: 104px 0">
<div style="%s">
<h2 data-heading-phrases style="%s">%s</h2>
<p style="margin-top: 14px; max-width: 640px; %s">%s</p>
<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%%), 1fr)); gap: 20px">
%s
</div>
</div>
</section>''' % (W, H2, cards_title, LEAD, cards_sub, '\n'.join(cards))
    body = '\n\n'.join([
        NAV,
        local_nav(name, '%s/月起' % price, '租用', order_href),
        hero, stmt, network_section(subject), config, services_section(), ai_section(order_href),
        steps_section('三步，用上你的 %s。' % name, RENT_STEPS),
        cta_section('现在就配一台 %s。' % name, '%s/月起，一个月起租。' % price, '租用', order_href),
        footer('价格为月租，含电费与网络；可选配置与价格以下单页显示为准。带宽规格与交付时效见服务条款。', [(name, None)]),
    ])
    return page(title, reveal(body), height=6100)


HI = '<span style="color: #f5f5f7">%s</span>'


def mac_mini():
    cards = [
        spec_card('M4 芯片', [('中央处理器', '10 核'), ('图形处理器', '10 核'), ('统一内存', '16GB 或 24GB'), ('固态硬盘', '256GB 或 512GB')], src(chip_from('Mac mini', 'M4')), 'Order.dc.html'),
        spec_card('M6 芯片', [('中央处理器', '12 核'), ('图形处理器', '12 核'), ('统一内存', '16GB、24GB、32GB'), ('固态硬盘', '256GB 至 2TB')], src(chip_from('Mac mini', 'M6')), 'Order.dc.html'),
        spec_card('M5 Pro 芯片', [('中央处理器', '15 核或 18 核'), ('图形处理器', '16 核或 20 核'), ('统一内存', '24GB、48GB、64GB'), ('固态硬盘', '512GB 至 8TB')], src(chip_from('Mac mini', 'M5 Pro')), 'Order.dc.html'),
    ]
    stmt = '<!--k:stmt_mini-->'
    return product('Mac mini', 'Mac mini', 'Mac mini 租赁', '一整台，按月租。', '独享的裸金属 Mac mini：一整台物理机只归你用，不是虚拟机。配独享家庭宽带和独立 IP，芯片、内存、存储都由你定。', src(model_from('Mac mini')), 'Order.dc.html',
                   'Mac mini 主视觉', stmt, '三款芯片，逐项自选。', '先选芯片，再按需要调整内存和存储。', cards)


def mac_studio():
    cards = [
        spec_card('M5 Max 芯片', [('中央处理器', '18 核'), ('图形处理器', '32 核或 40 核'), ('统一内存', '36GB、48GB、64GB、128GB'), ('固态硬盘', '512GB 至 8TB')], src(chip_from('Mac Studio', 'M5 Max')), 'OrderStudio.dc.html'),
        spec_card('M5 Ultra 芯片', [('中央处理器', '30 核或 36 核'), ('图形处理器', '64 核或 80 核'), ('统一内存', '96GB、256GB、512GB'), ('固态硬盘', '1TB 至 16TB')], src(chip_from('Mac Studio', 'M5 Ultra')), 'OrderStudio.dc.html'),
    ]
    stmt = '<!--k:stmt_studio-->'
    return product('Mac Studio', 'Mac Studio', 'Mac Studio 租赁', '专业级算力，随租随用。', '独享的裸金属 Mac Studio：M5 Max 或 M5 Ultra 芯片，一整台物理机只归你用。配独享家庭宽带和独立 IP，内存和存储逐项自选。', src(model_from('Mac Studio')), 'OrderStudio.dc.html',
                   'Mac Studio 主视觉', stmt, '两款芯片，逐项自选。', '先选芯片，再按需要调整处理器核心、内存和存储。', cards)


def hosting():
    hero = '''<section style="padding: 72px 0 0; text-align: center">
<div style="%s">
<h1><span style="display: block; font-size: 24px; font-weight: 600; line-height: 1.17">Mac 与电脑托管</span>
<span style="display: block; margin-top: 10px; font-size: clamp(44px, 6.2vw, 88px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.06; text-wrap: balance">你的电脑，住进金边机房。</span></h1>
<p style="max-width: 760px; margin: 20px auto 0; font-size: clamp(19px, 1.9vw, 24px); line-height: 1.33; text-wrap: balance">Mac 和台式电脑都能托管。独享家庭宽带，独立 IP，全天在线。</p>
<div style="%s">
<a class="btn" href="HostingApply.dc.html">申请托管</a>
<a class="btn2" href="Support.dc.html">咨询客服</a>
</div>
<p style="margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73">@@HOST@@/月起，宽带、IP 和电费全含</p>
<div style="margin-top: 56px; padding-bottom: 96px">%s</div>
</div>
</section>''' % (W, PILLS.replace('22px', '28px', 1), photo('数据中心通道（示意图）', '2400×1000', 440, slot='hosting-hero'))
    hero = hero.replace('@@HOST@@', src(host_price('Mac mini')))
    stmt = '''<section style="background: #000; padding: 128px 0">
<div style="%s">
<p style="max-width: 980px; font-size: clamp(28px, 3.4vw, 48px); font-weight: 600; letter-spacing: -0.01em; line-height: 1.2; color: #86868b; text-wrap: pretty"><!--k:stmt_hosting--></p>
</div>
</section>''' % W
    dev = [('box', 'Mac', 'Mac mini、Mac Studio 等桌面机型。体积小，功耗低，最适合长期在线。'),
           ('tower', '台式电脑', '塔式主机、小主机都可以。装什么系统、跑什么任务，由你决定。'),
           ('chat', '其他设备', '不确定能不能托管？把型号和功耗发给我们，我们来确认。')]
    devices = '''<section style="padding: 104px 0">
<div style="%s">
<h2 style="%s">这些设备，都能托管。</h2>
<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%%), 1fr)); gap: 20px">
%s</div>
</div>
</section>''' % (W, H2, ''.join('''<div style="%s">
%s
<h3 style="margin-top: 30px; font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 10px; %s">%s</p>
</div>
''' % (TILE.replace('#fff', '#f5f5f7'), icon(i), t, BODY, d) for i, t, d in dev))
    tier = lambda name, note, price: '''<article style="background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 8px; min-height: 40px; font-size: 14px; line-height: 1.43; color: #6e6e73">%s</p>
<dl style="margin-top: 16px; font-size: 14px; line-height: 1.43; flex: 1">
<div style="padding: 13px 0; border-top: 1px solid #d2d2d7">独享家庭宽带</div>
<div style="padding: 13px 0; border-top: 1px solid #d2d2d7">独立 IP</div>
<div style="padding: 13px 0; border-top: 1px solid #d2d2d7">电费全含</div>
<div style="padding: 13px 0; border-top: 1px solid #d2d2d7">人工看护</div>
</dl>
<p style="margin-top: 22px; padding-top: 20px; border-top: 1px solid #d2d2d7; font-size: 14px; color: #6e6e73; font-variant-numeric: tabular-nums">%s</p>
<a href="HostingApply.dc.html" style="margin-top: 6px; font-size: 17px; display: inline-flex; align-items: center; min-height: 44px">申请托管 ›</a>
</article>''' % (name, note, price_from(price))
    pricing = '''<section style="padding: 104px 0">
<div style="%s">
<h2 style="%s">按设备计费，按月付。</h2>
<p style="margin-top: 14px; max-width: 640px; %s">宽带、IP 和电费，都在托管费里。</p>
<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%%), 1fr)); gap: 20px">
%s
</div>
</div>
</section>''' % (W, H2, LEAD, '\n'.join([tier('Mac mini 托管', '体积小，功耗低。', src(host_price('Mac mini'))), tier('Mac Studio 托管', '适合长期跑重负载任务。', src(host_price('Mac Studio'))), tier('台式电脑托管', '塔式主机或小主机，按功耗分档。', src(host_price('desktop')))]))
    steps = [('提交申请', '填写设备信息。我们 [响应时间] 内联系你，确认报价。'), ('寄送设备', '付款后，按我们给的地址把设备寄到金边机房。'),
             ('上架开通', '签收后检查设备，接好电源和宽带，把连接信息发给你。'), ('远程使用', '随时远程连接。不想托管了，我们把设备寄回给你。')]
    body = '\n\n'.join([
        NAV, local_nav('设备托管', '%s/月起' % src(host_price('Mac mini')), '申请托管', 'HostingApply.dc.html'),
        hero, stmt, devices, network_section('设备'), pricing,
        steps_section('从寄出到上线，四步。', steps),
        cta_section('把设备交给我们。', '提交申请不会扣款，确认报价后再付款。', '申请托管', 'HostingApply.dc.html'),
        footer('托管费以客服确认的报价为准，含宽带、IP 与电费。', [('设备托管', None)]),
    ])
    return page('设备托管', reveal(body), height=5200)


def support():
    guide = lambda ic, title, steps: '''<article style="background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box">
%s
<h3 style="margin-top: 24px; font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<ol style="margin-top: 14px; padding-left: 20px; font-size: 17px; line-height: 1.47; color: #424245; display: flex; flex-direction: column; gap: 8px">%s</ol>
</article>''' % (icon(ic), title, ''.join('<li>%s</li>' % x for x in steps))
    guides = '''<section style="padding: 72px 0 104px">
<div style="%s">
<h2 style="%s">连接你的机器。</h2>
<p style="margin-top: 14px; max-width: 760px; %s">IP 地址、SSH 账号，以及 UU 远程和向日葵的连接信息都在「我的设备」里。Mac、Windows、手机都能连。</p>
<div style="margin-top: 44px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%%), 1fr)); gap: 20px">
%s
</div>
</div>
</section>''' % (W, H2, LEAD, '\n'.join([
        guide('screen', '屏幕共享', ['在你的 Mac 上打开系统自带的「屏幕共享」。', '输入「我的设备」里的独立 IP 地址。', '用「我的设备」里的账号和密码登录，直接操作桌面。']),
        guide('terminal', 'SSH 终端', ['打开终端，Windows 用 PowerShell。', '<!--k:ssh_step-->', '输入密码登录。配置密钥后可以免密。']),
        guide('devices', 'UU 远程与向日葵', ['在你的电脑或手机上安装 UU 远程或向日葵。', '输入「我的设备」里的设备代码（向日葵叫识别码）和连接密码。', '连接后即可操作桌面，Windows 电脑和手机都能用，不需要另一台 Mac。']),
    ]))
    faq = '''<section style="padding: 104px 0">
<div style="%s">
<h2 style="%s">常见问题。</h2>
<div style="margin-top: 40px; max-width: 820px; border-top: 1px solid #d2d2d7">
<sc-for list="{{faqs}}" as="f" hint-placeholder-count="9">
<div style="border-bottom: 1px solid #d2d2d7">
<button type="button" aria-expanded="{{f.open}}" onClick="{{f.toggle}}" style="width: 100%%; min-height: 76px; padding: 20px 0; background: none; border: 0; display: flex; align-items: center; justify-content: space-between; gap: 20px; text-align: left; font-size: 21px; font-weight: 600; line-height: 1.19">
<span>{{f.q}}</span>
<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1d1d1f" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="flex: none; transition: transform .25s; transform: {{f.turn}}"><path d="m5 9 7 7 7-7"/></svg>
</button>
<sc-if value="{{f.open}}" hint-placeholder-val="{{ true }}">
<p style="padding: 0 48px 28px 0; %s">{{f.a}}</p>
</sc-if>
</div>
</sc-for>
</div>
</div>
</section>''' % (W, H2, BODY)
    contact = lambda ic, title, text, link: '''<div style="%s">
%s
<h3 style="margin-top: 24px; font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 10px; %s">%s</p>
%s
</div>''' % (TILE.replace('44px 40px', '36px 32px'), icon(ic), title, BODY, text, link)
    contacts = '''<section style="background: #f5f5f7; padding: 104px 0">
<div style="%s">
<h2 style="%s">没找到答案？联系我们。</h2>
<p style="margin-top: 14px; %s">服务时间：[客服时间]</p>
<div style="margin-top: 44px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%%), 1fr)); gap: 20px">
%s
</div>
</div>
</section>''' % (W, H2, LEAD, '\n'.join([
        contact('ticket', '提交工单', '登录后在「我的设备」里对应的机器下提交，我们按顺序处理。', '<a href="Account.dc.html" style="margin-top: 8px; font-size: 17px; display: inline-flex; align-items: center; min-height: 44px">去我的设备 ›</a>'),
        contact('mail', '发邮件', '适合不着急的问题，或需要附上截图和日志的情况。', '<p style="margin-top: 14px; font-size: 17px; font-weight: 600">[客服邮箱]</p>'),
        contact('chat', '即时沟通', '下单前咨询、付款问题、紧急故障，直接找我们。', '<p style="margin-top: 14px; font-size: 17px; font-weight: 600">[微信 / Telegram 账号]</p>'),
    ]))
    body = '\n\n'.join([
        NAV,
        page_head('技术支持', '有问题，来这里。', '连接方法、网络说明和常见问题。'),
        guides, network_section('机器'), faq, contacts, footer('', [('技术支持', None)]),
    ])
    script = '''class Component extends DCLogic {
  state = { open: 0 };
  renderVals() {
    /*PRE:faq*/
    const open = (this.state || {}).open;
    const faqs = L.faqs.map((f, i) => ({
      ...f,
      open: open === i,
      turn: open === i ? 'rotate(180deg)' : 'none',
      toggle: () => this.setState({ open: open === i ? -1 : i })
    }));
    return { faqs };
  }
}
'''
    return page('技术支持', reveal(body), script, height=3600)


def language():
    from .i18n import LANGS
    english = {'zh-CN': 'Chinese (Simplified)', 'zh-TW': 'Chinese (Traditional)', 'en': 'English', 'ja': 'Japanese', 'ko': 'Korean', 'es': 'Spanish', 'fr': 'French', 'de': 'German', 'pt': 'Portuguese', 'ru': 'Russian'}
    cards = '\n'.join('''<a href="%s.dc.html" lang="%s" hreflang="%s" style="background: #f5f5f7; border-radius: 18px; padding: 24px 28px; box-sizing: border-box; display: flex; flex-direction: column; gap: 6px; min-height: 108px; color: #1d1d1f">
<span style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</span>
<span style="font-size: 14px; line-height: 1.43; color: #6e6e73">%s · <span style="font-family: ui-monospace, Menlo, Consolas, monospace">%s</span></span>
</a>''' % (f, code, hl, native, english[code], path) for code, hl, path, native, f, _og in LANGS)
    body = '\n\n'.join([
        NAV,
        page_head('语言', '选择语言。', '网站提供 10 种语言，每种语言有独立的网址。'),
        '''<main style="%s; padding-top: 48px; padding-bottom: 104px">
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%%), 1fr)); gap: 20px">
%s
</div>
<p style="margin-top: 28px; max-width: 720px; font-size: 14px; line-height: 1.43; color: #6e6e73">切换语言后会进入当前页面的对应语言版本。全部页面的 10 种语言版本在可部署的网站文件里；设计稿只放了各语言的首页。</p>
</main>''' % (W, cards),
        footer('', [('选择语言', None)]),
    ])
    return page('选择语言', body, height=1100)
