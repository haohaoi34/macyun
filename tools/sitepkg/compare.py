# The comparison page (/compare/, 2026-12): the five chips side by side, the price of each term, Mac mini or Mac Studio,
# renting, colocation or buying, and the four ways to get a Claude plan. Every amount comes from tools/prices.json through
# the page script (compare_script.js), so the live prices set in the back office repaint it; the words are numbered text
# of this template and named strings (@cmp.*, @cmpfaq.*) translated in tools/l10n_compare.py.
import json
from .common import *
from .prices import _P, script_data, hosting as host_price
from .cards import _script

SUB = 'scroll-margin-top: 64px'
CELL = 'padding: 16px 14px; border-top: 1px solid #d2d2d7; text-align: left; vertical-align: top'
ROWHEAD = ('position: sticky; left: 0; z-index: 1; background: #fff; padding: 16px 14px 16px 0; border-top: 1px solid #d2d2d7; '
           'text-align: left; vertical-align: top; font-weight: 400; color: #6e6e73')
SCROLL = 'margin-top: 44px; overflow-x: auto; -webkit-overflow-scrolling: touch'


def apple_from(model, chip):
    """Apple's US price of a chip's base configuration (tools/prices.json), as written in the Chinese source."""
    m = next(m for m in _P['mac'] if m['model'] == model)
    return '$%d' % next(c for c in m['chips'] if c['chip'] == chip)['variants'][0][2]


def section(sid, title, lead, inner, bg='#fff'):
    return '''<section id="%s" aria-labelledby="%s-h" style="background: %s; padding: 104px 0; %s">
<div style="%s">
<h2 id="%s-h" style="%s">%s</h2>
<p style="margin-top: 14px; max-width: 720px; %s">%s</p>
%s
</div>
</section>''' % (sid, sid, bg, SUB, W, sid, H2, title, LEAD, lead, inner)


def static_table(label, heads, rows, width=760, bg='#fff'):
    """A table written in the template: one header row, then (label, cells) rows. A cell that starts with {{ is filled by the script."""
    head = ''.join('<th scope="col" style="padding: 0 14px 16px; text-align: left; vertical-align: bottom; font-size: 17px; font-weight: 600; line-height: 1.24; color: #1d1d1f">%s</th>' % h for h in heads)
    body = ''.join('<tr><th scope="row" class="cmp-k" style="%s">%s</th>%s</tr>\n' % (ROWHEAD.replace('#fff', bg), r, ''.join('<td style="%s">%s</td>' % (CELL, c) for c in cells))
                   for r, cells in rows)
    return '''<div role="region" aria-label="%s" tabindex="0" style="%s">
<table style="width: 100%%; min-width: %dpx; border-collapse: collapse; table-layout: fixed; font-size: 14px; line-height: 1.43; color: #1d1d1f">
<thead><tr><th scope="col" class="cmp-k" style="position: sticky; left: 0; z-index: 1; background: %s; padding: 0 14px 16px 0"><span class="vh">项目</span></th>%s</tr></thead>
<tbody>
%s</tbody>
</table>
</div>''' % (label, SCROLL, width, bg, head, body)


def compare():
    hero = '''<section style="padding: 72px 0 40px; text-align: center">
<div style="%s">
<h1><span style="display: block; font-size: 24px; font-weight: 600; line-height: 1.17">比较机型</span>
<span style="display: block; margin-top: 10px; font-size: clamp(40px, 5.6vw, 72px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.07; text-wrap: balance; word-break: auto-phrase">Mac mini 和 Mac Studio 对比</span></h1>
<p style="max-width: 760px; margin: 20px auto 0; font-size: clamp(19px, 1.9vw, 24px); line-height: 1.33; text-wrap: balance">5 款芯片的配置和月租、不同租期的价格、租用和托管的区别，以及开通 Claude 会员的几种方式，都在这一页。</p>
</div>
</section>''' % W
    links = [('chips', '芯片配置'), ('terms', '租期价格'), ('choose', '怎么选'), ('ways', '租用方式'), ('claude', 'Claude 会员')]
    subnav = '''<nav aria-label="本页导航" style="position: sticky; top: 0; z-index: 5; background: rgba(255,255,255,0.88); backdrop-filter: saturate(180%%) blur(20px); -webkit-backdrop-filter: saturate(180%%) blur(20px); border-top: 1px solid rgba(0,0,0,0.08); border-bottom: 1px solid rgba(0,0,0,0.12)">
<div style="min-height: 52px; display: flex; align-items: center; overflow-x: auto; -webkit-overflow-scrolling: touch">
<ul class="cmp-nav">
%s
<li><a href="Providers.dc.html" style="display: inline-flex; align-items: center; min-height: 44px">对比同行 ›</a></li>
</ul>
</div>
</nav>''' % ('\n'.join('<li><a href="#%s" style="display: inline-flex; align-items: center; min-height: 44px">%s</a></li>' % l for l in links))

    # 1. The five chips. Columns come from the price list; the rows' names are text of this template.
    chip_rows = [('起步月租', 'from'), ('中央处理器', 'cpu'), ('图形处理器', 'gpu'), ('统一内存', 'mem'), ('固态硬盘', 'ssd'), ('适合', 'fit')]
    rows = ''.join('''<tr><th scope="row" class="cmp-k" style="%s">%s</th><sc-for list="{{chips}}" as="c"><td style="%s%s">{{c.%s}}</td></sc-for></tr>
''' % (ROWHEAD, label, CELL, '; font-size: 17px; font-weight: 600' if key == 'from' else '', key) for label, key in chip_rows)
    chips = '''<div role="region" aria-label="5 款芯片对比表" tabindex="0" style="%s">
<table style="width: 100%%; min-width: 900px; border-collapse: collapse; table-layout: fixed; font-size: 14px; line-height: 1.43; color: #1d1d1f">
<thead><tr><th scope="col" class="cmp-k" style="position: sticky; left: 0; z-index: 1; background: #fff; padding: 0 14px 18px 0"><span class="vh">项目</span></th>
<sc-for list="{{chips}}" as="c"><th scope="col" style="padding: 0 14px 18px; text-align: left; vertical-align: bottom"><span style="display: block; font-size: 12px; font-weight: 600; line-height: 1.33; color: #6e6e73">{{c.model}}</span><span style="display: block; margin-top: 2px; font-size: 24px; font-weight: 600; line-height: 1.17; color: #1d1d1f">{{c.chip}}</span></th></sc-for></tr></thead>
<tbody>
%s<tr><th scope="row" class="cmp-k" style="%s">网络</th><td colspan="{{count}}" style="%s">全部机型都配独享千兆家庭宽带和独立 IP，电费全含，机房在柬埔寨金边。</td></tr>
<tr><th scope="row" class="cmp-k" style="%s"><span class="vh">选配</span></th><sc-for list="{{chips}}" as="c"><td style="%s"><a href="{{c.href}}" aria-label="{{c.pick}}" style="display: inline-flex; align-items: center; min-height: 44px; font-size: 17px">选配这款 ›</a></td></sc-for></tr>
</tbody>
</table>
</div>''' % (SCROLL, rows, ROWHEAD, CELL, ROWHEAD, CELL)

    # 2. Terms: one row per chip, one column per term, the price per month after the term's discount.
    terms = '''<div role="region" aria-label="租期价格表" tabindex="0" style="%s">
<table style="width: 100%%; min-width: 720px; border-collapse: collapse; table-layout: fixed; font-size: 17px; line-height: 1.29; color: #1d1d1f; font-variant-numeric: tabular-nums">
<thead><tr><th scope="col" class="cmp-k" style="position: sticky; left: 0; z-index: 1; background: #f5f5f7; padding: 0 14px 16px 0; text-align: left; vertical-align: bottom; font-size: 14px; font-weight: 400; color: #6e6e73">折合每月</th>
<sc-for list="{{terms}}" as="t"><th scope="col" style="padding: 0 14px 16px; text-align: left; vertical-align: bottom"><span style="display: block; font-size: 17px; font-weight: 600; line-height: 1.24">{{t.label}}</span><span style="display: block; min-height: 18px; font-size: 12px; font-weight: 600; line-height: 1.5; color: #b64400">{{t.tag}}</span></th></sc-for></tr></thead>
<tbody>
<sc-for list="{{termRows}}" as="r"><tr><th scope="row" class="cmp-k" style="%s"><span style="display: block; font-size: 12px; font-weight: 600; color: #6e6e73">{{r.model}}</span><span style="display: block; font-size: 17px; font-weight: 600; color: #1d1d1f">{{r.chip}}</span></th><sc-for list="{{r.cells}}" as="p"><td style="%s">{{p}}</td></sc-for></tr></sc-for>
</tbody>
</table>
</div>
<p style="margin-top: 20px; font-size: 14px; line-height: 1.43; color: #6e6e73">价格为美元，以选配页显示为准。</p>''' % (SCROLL, ROWHEAD.replace('#fff', '#f5f5f7'), CELL)

    # 3. Mac mini or Mac Studio: a card per model, then three questions.
    models = '''<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%%), 1fr)); gap: 20px">
<sc-for list="{{models}}" as="m"><article style="background: #f5f5f7; border-radius: 28px; padding: 44px 40px; box-sizing: border-box; display: flex; flex-direction: column">
<h3 style="font-size: 32px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.13">{{m.name}}</h3>
<p style="margin-top: 8px; font-size: 17px; line-height: 1.47; color: #6e6e73">{{m.chips}}</p>
<dl style="margin-top: 24px; font-size: 14px; line-height: 1.43">
<div style="display: flex; justify-content: space-between; gap: 16px; padding: 13px 0; border-top: 1px solid #d2d2d7"><dt style="color: #6e6e73">起步月租</dt><dd style="text-align: right; font-weight: 600">{{m.from}}</dd></div>
<div style="display: flex; justify-content: space-between; gap: 16px; padding: 13px 0; border-top: 1px solid #d2d2d7"><dt style="color: #6e6e73">中央处理器</dt><dd style="text-align: right">{{m.cpu}}</dd></div>
<div style="display: flex; justify-content: space-between; gap: 16px; padding: 13px 0; border-top: 1px solid #d2d2d7"><dt style="color: #6e6e73">图形处理器</dt><dd style="text-align: right">{{m.gpu}}</dd></div>
<div style="display: flex; justify-content: space-between; gap: 16px; padding: 13px 0; border-top: 1px solid #d2d2d7"><dt style="color: #6e6e73">统一内存</dt><dd style="text-align: right">{{m.mem}}</dd></div>
<div style="display: flex; justify-content: space-between; gap: 16px; padding: 13px 0; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7"><dt style="color: #6e6e73">固态硬盘</dt><dd style="text-align: right">{{m.ssd}}</dd></div>
</dl>
<p style="margin-top: 20px; flex: 1; %s">{{m.fit}}</p>
<p style="margin-top: 18px; display: flex; flex-wrap: wrap; gap: 0 28px; font-size: 17px"><a href="{{m.more}}" aria-label="{{m.moreLabel}}" style="display: inline-flex; align-items: center; min-height: 44px">进一步了解 ›</a><a href="{{m.order}}" aria-label="{{m.pick}}" style="display: inline-flex; align-items: center; min-height: 44px">选配这款 ›</a></p>
</article></sc-for>
</div>
<h3 style="margin-top: 72px; font-size: 24px; font-weight: 600; line-height: 1.17">三个问题，帮你判断。</h3>
<ol style="margin-top: 20px; max-width: 820px; padding-left: 1.4em; list-style: decimal; %s">
<li style="padding-left: 4px">内存要超过 64GB 吗？要的话只能选 Mac Studio：M5 Max 最高 128GB，M5 Ultra 最高 512GB。</li>
<li style="margin-top: 12px; padding-left: 4px">主要跑 Claude Code、Xcode 编译和 CI 吗？大多数情况下 Mac mini 就够用；项目大、要同时跑多个任务时，选 M5 Pro。</li>
<li style="margin-top: 12px; padding-left: 4px">要做视频、3D 渲染，或者需要更多图形处理器核心？选 Mac Studio，从 M5 Max 起步。</li>
</ol>''' % (BODY, BODY.replace('#6e6e73', '#1d1d1f'))

    # 4. Renting, colocation or buying.
    ways = static_table('租用、托管和自己买的对比表', ['租用 MacYun 的 Mac', '托管你自己的设备', '自己买一台'], [
        ('机器归谁', ['我们的，租期内只归你使用', '你自己的', '你自己的']),
        ('前期投入', ['不需要，按月付租金', '不用再买机器，把设备寄到金边机房', '一次付清，例如 Mac mini M6 在 Apple 美国官网 %s 起' % apple_from('Mac mini', 'M6')]),
        ('每月费用', ['{{waysRent}}', '{{waysHost}}', '电费和网络自己付']),
        ('网络', ['独享千兆家庭宽带，独立 IP', '独享家庭宽带，独立 IP', '用你自己的网络']),
        ('维护', ['断电恢复、死机重启和硬件故障换机，都由我们处理', '上架、接电接网和人工看护由我们负责', '全部自己处理']),
        ('起租和退出', ['一个月起租，到期不续费就结束', '按月付费，不想托管了，我们把设备寄回给你', '不用了可以自己转卖']),
        ('适合', ['想马上用上、不想先花一大笔钱，或者只用几个月', '已经有 Mac 或台式电脑，想让它全天在线', '长期使用，并且方便自己照看机器']),
    ], width=760, bg='#f5f5f7')

    # 5. Claude: the shop's two products, the official plan and the subscription added to a rental.
    claude = static_table('开通 Claude 会员的四种方式对比表', ['官网自己订阅', 'Claude 代开', 'Claude 成品号', '租 Mac 时加购'], [
        ('怎么开通', ['在 Claude 官网用自己的账号付款订阅', '开在你自己的账号上，用订单页的兑换码兑换', '交付一个可以直接登录使用的新账号', '租 Mac 下单时勾选，由我们在你租的 Mac 上开通']),
        ('付款方式', ['官网支持的付款方式', '支付宝、USDT 或账户余额', '支付宝、USDT 或账户余额', '和 Mac 租金一起付']),
        ('每月价格', ['{{claudeOfficial}}', '以商品页为准', '以商品页为准', '{{claudeAddon}}']),
        ('需要租 Mac 吗', ['不需要', '不需要', '不需要', '需要']),
        ('账号被停用后', ['按 Anthropic 的申诉流程处理', '不含账号保障', '不含账号保障', '{{claudeGuard}}']),
        ('适合', ['能用官网支持的付款方式，想全部按官方规则来', '已经有账号，想保留原来的对话和项目', '还没有账号，或者想另用一个新账号', '在租的 Mac 上长期用 Claude Code 写代码']),
    ], width=860) + '''
<p style="margin-top: 28px; display: flex; flex-wrap: wrap; gap: 0 28px; font-size: 17px"><a href="Cards.dc.html" style="display: inline-flex; align-items: center; min-height: 44px">去商店看看 ›</a><a href="Order.dc.html" style="display: inline-flex; align-items: center; min-height: 44px">选配时加购 ›</a></p>'''

    body = '\n\n'.join([
        NAV, hero, subnav,
        section('chips', '5 款芯片，逐项比较。', '每台都是整台实体机，不做虚拟化。下表是各芯片可选的配置和起步月租，内存和存储在选配页逐项调整。', chips),
        section('terms', '租得越久，月价越低。', '有月付、季付、半年付和年付四种租期。下表是各芯片基础配置折合每月的价格；选了更大的内存和存储，整机租金按同样的折扣计算。AI 订阅不参与租期折扣。', terms, '#f5f5f7'),
        section('choose', 'Mac mini 还是 Mac Studio。', '两种机型的网络、服务和租期规则完全一样，区别在芯片、内存上限和价格。', models),
        section('ways', '租用、托管，还是自己买。', '三种方式都能让一台 Mac 全天在线，区别在于钱怎么付、机器归谁、维护谁来管。', ways, '#f5f5f7'),
        section('claude', '开通 Claude 会员的四种方式。', '不管选哪种，账号都只能本人使用，不能和别人共用。可以按有没有账号、怎么付款、要不要售后保障来选。', claude),
        faq_block('常见问题。', '#f5f5f7'),
        cta_section('选好了，就去配一台。', '一个月起租。有现货的配置，付款后立即开通。', '选配 Mac mini', 'Order.dc.html', '选配 Mac Studio', 'OrderStudio.dc.html'),
        footer(T['zh-CN']['f_note'], [('比较机型', None)]),
    ])
    script = _script('compare_script.js') \
        .replace('/*PRICES*/null', 'MacyunRT.prices(%s, this)' % json.dumps(script_data())) \
        .replace('/*HOST*/null', '%s' % json.dumps(host_price('Mac mini') / 100))
    return page('比较机型', body, script, height=9800)


# The provider comparison page (/compare/providers/, 2026-12): the same entry Mac mini from seven providers. Other providers'
# prices were read on their own pricing pages on the date in AS_OF and are written here by hand; ours come from the price list.
AS_OF = '2026 年 12 月 6 日'
# name, entry configuration, monthly price, M6 monthly price, billing, data center, hardware, source
PROVIDERS = [
    ('MacStadium', 'M4 · 16GB · 256GB', '$149', '未列出', '按月预付，也可年付', '官网未写明', '整台独享实体机', 'https://macstadium.com/pricing'),
    ('Mac Mini Vault', 'M4 · 16GB · 256GB', '$134.99', '$149.99', '按月，随时取消', '美国密尔沃基、凤凰城', '整台独享实体机', 'https://www.macminivault.com/dedicated-mac-mini/'),
    ('Scaleway', 'M4 · 16GB · 256GB', '€149', '未列出', '按月，也可按小时（€0.22/小时）', '法国', '独享 Mac mini', 'https://www.scaleway.com/en/pricing/apple-silicon/'),
    ('AWS EC2 Mac', 'M4 · 24GB · 2TB 本地存储', '约 $898', '未列出', '按秒计费，每次至少 24 小时；美东 $1.23/小时', '美国、欧洲、悉尼等区域', '专用主机上的裸金属实例', 'https://aws.amazon.com/ec2/instance-types/mac/'),
    ('RunMini', 'M4 · 16GB · 256GB', '$109', '未列出', '日租 $19、周租 $59、月租、季租 $299', '新加坡、中国香港、美国西部', '官网未写明', 'https://runmini.com/zh/'),
    ('Rentamac', 'M4 · 16GB · 256GB', '$119', '$129', '按月，随时取消', '欧洲（官网未写城市）', '整台独享实体机', 'https://rentamac.io/pricing/'),
]


def providers():
    hero = '''<section style="padding: 72px 0 56px; text-align: center">
<div style="%s">
<h1><span style="display: block; font-size: 24px; font-weight: 600; line-height: 1.17">MacYun 和同行</span>
<span style="display: block; margin-top: 10px; font-size: clamp(40px, 5.6vw, 72px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.07; text-wrap: balance; word-break: auto-phrase">云 Mac 服务商对比</span></h1>
<p style="max-width: 760px; margin: 20px auto 0; font-size: clamp(19px, 1.9vw, 24px); line-height: 1.33; text-wrap: balance">同样一台 M4 Mac mini，MacYun 和六家同行每月多少钱、怎么计费、机房在哪，一张表看清。</p>
</div>
</section>''' % W
    heads = ['入门配置', '月价', 'M6 月价', '计费方式', '机房', '硬件']
    th = ''.join('<th scope="col" style="padding: 0 14px 16px; text-align: left; vertical-align: bottom; font-size: 14px; font-weight: 600; color: #1d1d1f">%s</th>' % h for h in heads)
    ours = ('<tr><th scope="row" class="cmp-k" style="%s; color: #1d1d1f; font-weight: 600; font-size: 17px">MacYun</th>'
            '<td style="%s">M4 · 16GB · 256GB</td><td style="%s; font-size: 17px; font-weight: 600">{{m4}}</td><td style="%s; font-size: 17px; font-weight: 600">{{m6}}</td>'
            '<td style="%s">按月，一个月起租；季付到年付最多 85 折</td><td style="%s">柬埔寨金边</td><td style="%s">整台独享实体机</td></tr>\n') % (
        ROWHEAD.replace('#fff', '#f5f5f7'), *[CELL + '; background: #f5f5f7'] * 6)
    others = ''.join(('<tr><th scope="row" class="cmp-k" style="%s; color: #1d1d1f; font-weight: 600; font-size: 17px">%s</th>' + '<td style="%s">%s</td>' * 6 + '</tr>\n') % (
        (ROWHEAD, name) + sum(((CELL + ('; font-size: 17px' if i in (1, 2) else ''), v) for i, v in enumerate(vals)), ()))
        for name, *vals in [p[:7] for p in PROVIDERS])
    table = '''<div role="region" aria-label="云 Mac 服务商对比表" tabindex="0" style="%s">
<table style="width: 100%%; min-width: 1000px; border-collapse: collapse; table-layout: fixed; font-size: 14px; line-height: 1.43; color: #1d1d1f; font-variant-numeric: tabular-nums">
<thead><tr><th scope="col" class="cmp-k" style="position: sticky; left: 0; z-index: 1; background: #fff; padding: 0 14px 16px 0; text-align: left; vertical-align: bottom; font-size: 14px; font-weight: 400; color: #6e6e73">服务商</th>%s</tr></thead>
<tbody>
%s%s</tbody>
</table>
</div>
<p style="margin-top: 20px; max-width: 820px; font-size: 14px; line-height: 1.43; color: #6e6e73">同行价格是 %s从各家官网查到的公开价，不含税，以各家官网为准。AWS 的月价按美东区域每小时 $1.23、一个月 730 小时估算。我们的价格以选配页为准。</p>''' % (
        SCROLL, th, ours, others, AS_OF)

    when = [
        ('只用几个小时或几天', 'AWS EC2 Mac 按秒计费（每次至少 24 小时），Scaleway 可以按小时计费，RunMini 有日租和周租。我们一个月起租，短时间用不划算。'),
        ('用户和服务器都在欧洲或美国', 'Scaleway 的机房在法国，Mac Mini Vault 在美国，Rentamac 在欧洲。离用户近，延迟更低。我们的机房在柬埔寨金边，离东南亚和中国更近。'),
        ('已经在用 AWS', 'EC2 Mac 能直接用 AWS 的网络、权限和计费体系，和现有的构建流水线打通更省事，代价是按月算明显更贵。'),
        ('想按月租一台、用支付宝或 USDT 付款', '这是我们最擅长的：M4 Mac mini 月租在这几家里属于较低的一档，支付宝、USDT 和账户余额都能付，租 Mac 时还能一起加购 Claude 订阅。'),
    ]
    when_html = '''<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%%), 1fr)); gap: 20px">
%s</div>''' % ''.join('''<div style="%s">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 10px; %s">%s</p>
</div>
''' % (TILE, t, BODY, d) for t, d in when)

    ours_list = [
        ('整台实体机，不做虚拟化', '每台 Mac 租期内只给你一人使用，处理器、内存和硬盘都不和别人共享，登录后运行 sysctl -n kern.hv_vmm_present 返回 0 即可验证。'),
        ('每台一条宽带、一个 IP', '每台机器单独接一条金边本地的千兆家庭宽带，配一个独立 IP，带宽不和其他用户分摊。'),
        ('支付宝、USDT 和账户余额', '按美元定价，用支付宝付款时按页面显示的汇率换算成人民币。'),
        ('人工客服，[客服时间]', '断电恢复、死机重启和硬件故障换机都由我们处理，联系方式见客服页。'),
    ]
    ours_html = '''<ul style="margin-top: 44px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%%), 1fr)); gap: 0 40px">
%s</ul>''' % ''.join('''<li style="padding: 24px 0; border-top: 1px solid #d2d2d7">
<h3 style="font-size: 21px; font-weight: 600; line-height: 1.19">%s</h3>
<p style="margin-top: 8px; %s">%s</p>
</li>
''' % (t, BODY, d) for t, d in ours_list)

    sources = '''<h3 style="margin-top: 56px; font-size: 17px; font-weight: 600">价格来源</h3>
<ul style="margin-top: 6px; list-style: none; display: flex; flex-wrap: wrap; gap: 0 24px; font-size: 14px; line-height: 1.43">
%s</ul>''' % ''.join('<li><a href="%s" rel="nofollow noopener" target="_blank" style="display: inline-flex; align-items: center; min-height: 32px">%s</a></li>\n' % (p[7], p[0]) for p in PROVIDERS)

    body = '\n\n'.join([
        NAV, hero,
        section('table', '同一台 M4 Mac mini，七家怎么卖。', '都按 M4 芯片、16GB 内存、256GB 硬盘的入门配置比较（AWS 只有 24GB 一种）。表里是各家官网写明的内容，没写的就标「未列出」或「官网未写明」。', table + sources),
        section('when', '什么时候选同行更合适。', '没有一家适合所有人。下面几种情况，别家可能更合适。', when_html, '#f5f5f7'),
        section('ours', '我们的做法。', '如果你需要按月租一台 Mac 长期用，下面是我们和同行比的时候，你可以核对的几件事。', ours_html + '''
<p style="margin-top: 28px; display: flex; flex-wrap: wrap; gap: 0 28px; font-size: 17px"><a href="Compare.dc.html" style="display: inline-flex; align-items: center; min-height: 44px">比较 Mac mini 和 Mac Studio ›</a><a href="Support.dc.html" style="display: inline-flex; align-items: center; min-height: 44px">咨询客服 ›</a></p>'''),
        faq_block('常见问题。', '#f5f5f7'),
        cta_section('一个月起租，先试试看。', '有现货的配置，付款后立即开通。', '选配 Mac mini', 'Order.dc.html', '选配 Mac Studio', 'OrderStudio.dc.html'),
        footer(T['zh-CN']['f_note'], [('比较机型', 'Compare.dc.html'), ('云 Mac 服务商对比', None)]),
    ])
    script = _script('providers_script.js').replace('/*PRICES*/null', 'MacyunRT.prices(%s, this)' % json.dumps(script_data()))
    return page('服务商对比', body, script, height=6800)
