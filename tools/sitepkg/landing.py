# Landing pages added in 2026-12: three use cases (Claude Code, iOS development and CI, round-the-clock automation), the price
# list, security and data handling, and the about page. Every statement about the service repeats what the terms, the privacy
# policy, the refund rules, site.config.json ("business", through the bracketed labels of biz.py) or tools/prices.json already
# say; amounts come from the price list through the page scripts, so the live prices set in the back office repaint them.
# The words are numbered text of these templates and named strings, translated in tools/l10n_landing.py.
import json
from .common import *
from .prices import script_data, hosting as host_price
from .cards import _script
from .compare import section, SCROLL, CELL, ROWHEAD

PILLS = 'margin-top: 28px; display: flex; flex-wrap: wrap; justify-content: center; gap: 12px 14px'
CARD = 'background: %s; border-radius: 28px; padding: 36px 32px 28px; box-sizing: border-box; display: flex; flex-direction: column'
GRID = 'margin-top: 52px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(%s, 100%%), 1fr)); gap: 20px'
LINKS = 'margin-top: 28px; display: flex; flex-wrap: wrap; gap: 0 28px; font-size: 17px'
LINK = 'display: inline-flex; align-items: center; min-height: 44px'


def hero(eyebrow, title, sub, note, primary=('选配 Mac mini', 'Order.dc.html'), secondary=('比较全部配置', 'Compare.dc.html')):
    note_html = ('\n<p style="margin-top: 18px; font-size: 14px; line-height: 1.43; color: #6e6e73">%s</p>' % note) if note else ''
    return '''<section style="padding: 72px 0 96px; text-align: center">
<div style="%s">
<p style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</p>
<h1><span style="display: block; margin-top: 10px; font-size: clamp(40px, 5.6vw, 72px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.07; text-wrap: balance; word-break: auto-phrase">%s</span></h1>
<p style="max-width: 760px; margin: 20px auto 0; font-size: clamp(19px, 1.9vw, 24px); line-height: 1.33; text-wrap: balance">%s</p>
<div style="%s">
<a class="btn" href="%s">%s</a>
<a class="btn2" href="%s">%s</a>
</div>%s
</div>
</section>''' % (W, eyebrow, title, sub, PILLS, primary[1], primary[0], secondary[1], secondary[0], note_html)


def tiles(items, width='420px'):
    """Cards with a heading and a paragraph, two to a row, on a grey section."""
    return '<ul style="%s">\n%s</ul>' % (GRID % width, ''.join('''<li style="%s">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 10px; %s">%s</p>
</li>
''' % (TILE, t, BODY, d) for t, d in items))


def rules(items):
    """A list of short statements under a hairline, two to a row."""
    return '''<ul style="margin-top: 44px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%%), 1fr)); gap: 0 40px">
%s</ul>''' % ''.join('''<li style="padding: 24px 0; border-top: 1px solid #d2d2d7">
<h3 style="font-size: 21px; font-weight: 600; line-height: 1.19">%s</h3>
<p style="margin-top: 8px; %s">%s</p>
</li>
''' % (t, BODY, d) for t, d in items)


def configs(items, card='#fff'):
    """Recommended configurations: name, the script value holding its starting price, what it suits, where to order it.
    card: the cards' colour (white on a grey section, grey on a white one)."""
    return '<ul style="%s">\n%s</ul>' % (GRID % '300px', ''.join('''<li style="%s">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 6px; font-size: 17px; font-weight: 600; line-height: 1.47; color: #1d1d1f">{{%s}}</p>
<p style="margin-top: 12px; %s">%s</p>
<a href="%s" style="margin-top: auto; padding-top: 16px; %s; font-size: 17px">去选配 ›</a>
</li>
''' % (CARD % card, name, var, BODY, d, href, LINK) for name, var, d, href in items))


def links(items):
    return '<p style="%s">%s</p>' % (LINKS, ''.join('<a href="%s" style="%s">%s</a>' % (h, LINK, t) for t, h in items))


def script(prefix, extra=''):
    """Starting prices of every chip ({{m4}}, {{m6}}, {{m5pro}}, {{m5max}}, {{m5ultra}}, as "US$99.90/月起") and the questions."""
    js = _script('landing_script.js').replace('/*PRE:order,FAQ*/', '/*PRE:order,%s*/' % prefix).replace('L.FAQs', 'L.%ss' % prefix)
    return js.replace('/*PRICES*/null', 'MacyunRT.prices(%s, this)' % json.dumps(script_data()))


# ---------------------------------------------------------------- the three use cases

def use_claude():
    body = '\n\n'.join([
        NAV,
        hero('Claude Code 远程开发', '租一台 Mac 跑 Claude Code', '整台实体 Mac 全天在线，SSH 连上就能用。你的电脑关机了，任务照样在跑。',
             'M4 Mac mini {{m4}}，电费、宽带和独立 IP 全含'),
        section('why', '为什么单独用一台 Mac。', 'Claude Code 在终端里运行，模型在 Anthropic 的服务器上计算。它需要的是一台一直开着、网络稳定、能装开发工具的电脑。', tiles([
            ('关掉电脑，任务不停', '长任务放在远程 Mac 上，配合 tmux 在后台运行，断开 SSH 也不会中断。第二天连上，接着看结果。'),
            ('整台实体机，只归你', '不是虚拟机，处理器、内存和硬盘都不和别人共享。你有管理员权限，开发工具想装什么就装什么。'),
            ('独享宽带和独立 IP', '每台单独接一条金边本地的千兆家庭宽带，配一个独立 IP，不和其他用户共用。'),
            ('真正的 macOS', '项目要用 Xcode、iOS 模拟器或只能在 macOS 上运行的工具时，Claude Code 可以直接在这台 Mac 上构建和测试。'),
        ]), '#f5f5f7'),
        steps_section('从下单到第一次运行。', [
            ('选配置并付款', '只跑 Claude Code，M4 Mac mini 就够用。有现货的配置，付款后立即开通。'),
            ('用 SSH 连上', 'IP 地址、SSH 账号和密码都在「我的设备」里。Windows 用 PowerShell，Mac 用终端。首次登录先改密码。'),
            ('安装并登录 Claude Code', '按 Anthropic 官方文档安装，再用你的 Claude 订阅登录。Pro、Max、Ultra 订阅都包含 Claude Code。'),
            ('在 tmux 里开始', '在 tmux 会话里运行 claude。断线后用 tmux attach 回到原来的会话。'),
        ], '#fff', '#f5f5f7'),
        section('config', '选多大的配置。', 'Claude Code 本身占用不多，配置主要看你要在这台 Mac 上编译和测试什么。', configs([
            ('M4 Mac mini', 'm4', '只跑 Claude Code、脚本，以及网页和后端项目。', 'Order.dc.html'),
            ('M6 Mac mini', 'm6', '要用 Xcode 编译 iOS 项目，或者同时开几个 Claude Code 会话。', 'Order.dc.html'),
            ('M5 Pro Mac mini', 'm5pro', '大型项目编译和更重的测试任务。', 'Order.dc.html'),
        ]), '#f5f5f7'),
        section('plan', '还没有 Claude 订阅？', '租 Mac 时可以加购 Claude 订阅，由我们直接在你租用的这台 Mac 上开通，进度在「我的设备」里查看。已经有订阅的，用你自己的账号登录就行。',
                links([('比较开通 Claude 会员的方式 ›', 'Compare.dc.html#claude'), ('看看 Claude 代开 ›', 'Cards.dc.html')])),
        faq_block('常见问题。', '#f5f5f7'),
        cta_section('先租一个月，把 Claude Code 跑起来。', '有现货的配置，付款后立即开通。', '选配 Mac mini', 'Order.dc.html'),
        footer(T['zh-CN']['f_note'], [('Claude Code 远程开发', None)]),
    ])
    return page('Claude Code 远程开发', body, script('ccfaq'), height=6200)


def use_ios():
    body = '\n\n'.join([
        NAV,
        hero('iOS 开发与 CI', 'iOS 开发和 CI 构建用的 Mac', 'Xcode 只能在 macOS 上运行。租一台实体 Mac，远程写代码、跑模拟器、打包上架，或者把它接进你的 CI 当构建机。',
             'M6 Mac mini {{m6}}，电费、宽带和独立 IP 全含'),
        section('why', '一台随时可用的 Mac。', '整台机器只给你用，全天在线，你有管理员权限。', tiles([
            ('完整的 Xcode', '装好 Xcode 后，模拟器、签名、归档和上传都能用，和你桌上的 Mac 一样。'),
            ('接进你的 CI', '可以注册成 GitHub Actions 的自托管运行器，也可以当 GitLab Runner 或 Jenkins 的构建节点。机器全天在线，任务随时开跑。'),
            ('构建缓存留在本机', '租期内硬盘只归你，DerivedData、依赖缓存和模拟器都留在这台 Mac 上，下次构建不用从头开始。'),
            ('Windows 和 Linux 也能用', '在 Windows 或 Linux 电脑上用 SSH、屏幕共享（VNC）、UU 远程或向日葵连上去，就能在这台 Mac 上开发。'),
        ]), '#f5f5f7'),
        steps_section('从开通到第一次构建。', [
            ('选配置并付款', '日常 iOS 开发选 M6；大型项目或要同时跑多个模拟器，选 M5 Pro。'),
            ('装好 Xcode', '用 SSH 或屏幕共享登录，安装 Xcode 和命令行工具，用 xcodebuild 确认项目能编译。'),
            ('导入签名证书', '把开发和发布证书导入这台 Mac 的钥匙串，用你自己的 Apple 开发者账号签名和上传。'),
            ('注册成构建节点', '在 GitHub、GitLab 或 Jenkins 里添加这台 Mac，按提示安装运行器，设成开机自动运行。'),
        ], '#fff', '#f5f5f7'),
        section('config', '选多大的配置。', 'Xcode 编译主要吃处理器和内存。下面是按工作量给的建议，内存和硬盘都可以在选配页加。', configs([
            ('M4 Mac mini', 'm4', '小项目、偶尔打包，或只跑单元测试的轻量 CI。', 'Order.dc.html'),
            ('M6 Mac mini', 'm6', '日常 iOS 开发和 Xcode 编译。', 'Order.dc.html'),
            ('M5 Pro Mac mini', 'm5pro', '大型项目编译、多个模拟器并行和更重的 CI 任务。', 'Order.dc.html'),
        ]), '#f5f5f7'),
        section('compare', '想和同行比一比？', '同一台 M4 Mac mini，MacYun 和 AWS EC2 Mac、MacStadium 等六家同行每月多少钱、怎么计费，都列在服务商对比页。',
                links([('看服务商对比 ›', 'Providers.dc.html'), ('比较 Mac mini 和 Mac Studio ›', 'Compare.dc.html')])),
        faq_block('常见问题。', '#f5f5f7'),
        cta_section('先租一个月，把构建跑通。', '有现货的配置，付款后立即开通。', '选配 Mac mini', 'Order.dc.html'),
        footer(T['zh-CN']['f_note'], [('iOS 开发与 CI', None)]),
    ])
    return page('iOS 开发与 CI', body, script('iosfaq'), height=6000)


def use_automation():
    body = '\n\n'.join([
        NAV,
        hero('7×24 自动化', '一台不关机的 Mac，跑你的自动化和 AI 智能体', '定时脚本、长时间运行的 AI 智能体、需要 macOS 的自动化任务，都可以放在这台实体 Mac 上。供电、网络和重启由我们负责。',
             'M4 Mac mini {{m4}}，电费、宽带和独立 IP 全含'),
        section('why', '交给一台专门的机器。', '自己的电脑要休息、要出门、要重启。专门的一台 Mac 可以一直开着。', tiles([
            ('全天在线', '机器放在金边机房全天在线。断电恢复、死机重启和硬件故障换机，都由我们处理。'),
            ('macOS 才有的自动化', 'AppleScript、快捷指令、launchd 定时任务，以及只能在 Mac 上运行的应用，都能在这台机器上跑。'),
            ('独享宽带和独立 IP', '每台单独一条家庭宽带和一个独立 IP，带宽不和别人分摊，出口位置在柬埔寨金边。'),
            ('用 API 管理机器', '通过 MacYun API 查询库存、下单开通、续费并读取连接信息，可以写进你自己的程序。API 权限需要单独申请。'),
        ]), '#f5f5f7'),
        section('tasks', '适合放在这里的任务。', '下面几类任务，最需要一台一直开着的 Mac。', rules([
            ('长时间运行的 AI 智能体', '让 Claude Code 等智能体在 tmux 里连续工作几个小时，你随时连上去看进度。'),
            ('定时任务和数据处理', '用 launchd 或 cron 定时运行脚本，处理文件、生成报表、同步数据。'),
            ('macOS 应用的自动化测试', '需要真实 macOS 环境的界面测试和回归测试。'),
            ('构建和发布', '代码合并后自动编译、打包，把结果传到你指定的地方。'),
        ])),
        section('setup', '让任务一直跑下去。', '机器开着只是第一步。下面几项设置，能让任务在断线、重启之后接着跑。', rules([
            ('确认不会睡眠', '用 pmset -g 查看电源设置，需要时用 pmset 或 caffeinate 让系统保持唤醒。'),
            ('用 launchd 开机自启', '把需要常驻的程序写成 LaunchAgent 或 LaunchDaemon，机器重启后自动运行。'),
            ('交互式任务放进 tmux', '在 tmux 里运行，断开 SSH 不会中断，回来用 tmux attach 接着看。'),
            ('自己定期备份', '设备上的数据由你自己备份。重要的结果，定期同步到你自己的存储。'),
        ]), '#f5f5f7'),
        section('config', '选多大的配置。', '大多数脚本和单个智能体，入门配置就够了。任务越多、越重，再往上选。', configs([
            ('M4 Mac mini', 'm4', '脚本、定时任务和单个智能体。', 'Order.dc.html'),
            ('M6 Mac mini', 'm6', '同时运行几个智能体，或者需要编译的自动化任务。', 'Order.dc.html'),
            ('M5 Pro Mac mini', 'm5pro', '更重的并行任务和自动化测试。', 'Order.dc.html'),
        ], '#f5f5f7') + links([('查看 API 文档 ›', 'Developers.dc.html')])),
        faq_block('常见问题。', '#f5f5f7'),
        cta_section('先租一个月，让任务跑起来。', '有现货的配置，付款后立即开通。', '选配 Mac mini', 'Order.dc.html'),
        footer(T['zh-CN']['f_note'], [('7×24 自动化', None)]),
    ])
    return page('7×24 自动化', body, script('autofaq'), height=6800)


# ---------------------------------------------------------------- prices

def pricing():
    hero_html = hero('价格', 'Mac 租用价格', '按月租用整台实体 Mac，电费、宽带和独立 IP 全含，不另外收费。租得越久，每月越便宜。', '',
                     ('选配 Mac mini', 'Order.dc.html'), ('选配 Mac Studio', 'OrderStudio.dc.html'))
    start = '''<ul style="%s">
<sc-for list="{{chips}}" as="c" hint-placeholder-count="5">
<li style="%s">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">{{c.name}}</h3>
<p style="margin-top: 6px; font-size: 17px; font-weight: 600; line-height: 1.47; color: #1d1d1f">{{c.from}}</p>
<p style="margin-top: 12px; %s">{{c.spec}}</p>
<a href="{{c.href}}" style="margin-top: auto; padding-top: 16px; %s; font-size: 17px">去选配 ›</a>
</li>
</sc-for>
</ul>''' % (GRID % '180px', CARD % '#fff', BODY, LINK)

    terms = '''<div role="region" aria-label="各租期折合每月的价格" tabindex="0" style="%s">
<table style="width: 100%%; min-width: 760px; border-collapse: collapse; table-layout: fixed; font-size: 17px; line-height: 1.47; color: #1d1d1f; font-variant-numeric: tabular-nums">
<thead><tr><th scope="col" class="cmp-k" style="position: sticky; left: 0; z-index: 1; background: #fff; padding: 0 14px 16px 0; text-align: left; font-size: 14px; font-weight: 400; color: #6e6e73">芯片</th>
<sc-for list="{{terms}}" as="t" hint-placeholder-count="4"><th scope="col" style="padding: 0 14px 16px; text-align: left; vertical-align: bottom; font-size: 17px; font-weight: 600; line-height: 1.24">{{t.label}}<span style="display: block; font-size: 14px; font-weight: 400; color: #6e6e73">{{t.tag}}</span></th></sc-for></tr></thead>
<tbody>
<sc-for list="{{termRows}}" as="r" hint-placeholder-count="5"><tr><th scope="row" class="cmp-k" style="%s; color: #1d1d1f; font-weight: 600">{{r.name}}</th><sc-for list="{{r.cells}}" as="v" hint-placeholder-count="4"><td style="%s">{{v}}</td></sc-for></tr></sc-for>
</tbody>
</table>
</div>
<p style="margin-top: 20px; max-width: 820px; font-size: 14px; line-height: 1.43; color: #6e6e73">表中是各芯片基础配置折合每月的价格，按所选租期一次付清。</p>''' % (SCROLL, ROWHEAD, CELL)

    upgrades = '''<div role="region" aria-label="升级的每月加价" tabindex="0" style="%s">
<table style="width: 100%%; min-width: 900px; border-collapse: collapse; table-layout: fixed; font-size: 14px; line-height: 1.43; color: #1d1d1f; font-variant-numeric: tabular-nums">
<thead><tr><th scope="col" class="cmp-k" style="position: sticky; left: 0; z-index: 1; background: #f5f5f7; padding: 0 14px 16px 0; text-align: left; font-size: 14px; font-weight: 400; color: #6e6e73">芯片</th>
<th scope="col" style="padding: 0 14px 16px; text-align: left; font-size: 17px; font-weight: 600">处理器</th><th scope="col" style="padding: 0 14px 16px; text-align: left; font-size: 17px; font-weight: 600">统一内存</th><th scope="col" style="padding: 0 14px 16px; text-align: left; font-size: 17px; font-weight: 600">固态硬盘</th></tr></thead>
<tbody>
<sc-for list="{{upRows}}" as="r" hint-placeholder-count="5"><tr><th scope="row" class="cmp-k" style="%s; color: #1d1d1f; font-weight: 600">{{r.name}}</th><td style="%s">{{r.cpu}}</td><td style="%s">{{r.mem}}</td><td style="%s">{{r.ssd}}</td></tr></sc-for>
</tbody>
</table>
</div>
<p style="margin-top: 20px; max-width: 820px; font-size: 14px; line-height: 1.43; color: #6e6e73">加价按月计，和机器租金一起享受租期折扣。标 * 的内存只能搭配指定的处理器版本，可选的组合以选配页为准。</p>''' % (SCROLL, ROWHEAD.replace('#fff', '#f5f5f7'), CELL, CELL, CELL)

    included = rules([
        ('整台实体机', '整台 Mac 只给你用，不做虚拟化，处理器、内存和硬盘都不和别人共享。'),
        ('独享宽带和独立 IP', '每台单独一条金边本地的千兆家庭宽带，配一个独立 IP。'),
        ('电费和网络', '月租就是全部费用，电费和网络不另外收取。'),
        ('机房运维', '断电恢复、死机重启和硬件故障换机，都由我们处理。'),
    ])

    others = '''<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%%), 1fr)); gap: 20px">
<div style="%s">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">托管你自己的设备</h3>
<p style="margin-top: 10px; %s"><sc-for list="{{hostLines}}" as="h" hint-placeholder-count="3"><span style="display: block">{{h.t}}</span></sc-for></p>
<p style="margin-top: 10px; %s">宽带、独立 IP 和电费全含。</p>
<a href="Hosting.dc.html" style="margin-top: 12px; %s; font-size: 17px">了解设备托管 ›</a>
</div>
<div style="%s">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">随租用加购 Claude 订阅</h3>
<p style="margin-top: 10px; %s"><sc-for list="{{claudePlans}}" as="c" hint-placeholder-count="3"><span style="display: block">{{c.t}}</span></sc-for></p>
<p style="margin-top: 10px; %s">{{claudeGuard}}</p>
<a href="Compare.dc.html#claude" style="margin-top: 12px; %s; font-size: 17px">比较开通方式 ›</a>
</div>
<div style="%s">
<h3 style="font-size: 24px; font-weight: 600; line-height: 1.17">Claude 代开和成品号</h3>
<p style="margin-top: 10px; %s">单独购买，不用租机器。每个商品的价格、适用范围和发货时间写在商品页上。</p>
<a href="Cards.dc.html" style="margin-top: 12px; %s; font-size: 17px">查看全部商品 ›</a>
</div>
</div>''' % (TILE, BODY, BODY, LINK, TILE, BODY, BODY, LINK, TILE, BODY, LINK)

    pay = rules([
        ('支付宝、USDT 和账户余额', '价格以美元标示。用支付宝付款时，按页面显示的汇率换算成人民币；用 USDT 付款时，支付等值的 USDT。按所选租期一次付清。'),
        ('交付前取消，全额退款', '付款后、设备交付前，可以随时取消订单并全额退款。'),
        ('因我们的原因用不了，全额退款', '交付后 [无理由退款时限] 内，因我们的原因导致设备无法正常使用、又没能及时解决的，全额退款。'),
        ('中途退租，按天结算', '已使用的时间按天计费，日费是月付价格的 1/30，剩余费用退还；享受了租期折扣的，已用部分按月付价格重新计算。'),
    ]) + links([('退款规则 ›', 'Refund.dc.html'), ('服务条款 ›', 'Terms.dc.html')])

    body = '\n\n'.join([
        NAV, hero_html,
        section('start', '每款芯片的起步价。', '下面是基础配置的月租。内存、硬盘和处理器版本可以在选配页调整。', start, '#f5f5f7'),
        section('terms', '租得越久越便宜。', '季付 95 折，半年付 9 折，年付 85 折。折扣对整台机器的租金生效，内存和硬盘的加价也一起打折。', terms),
        section('upgrades', '升级的价格。', '在基础配置上加内存、加硬盘，或换核心更多的处理器版本，每月的加价如下。', upgrades, '#f5f5f7'),
        section('included', '月租里包含什么。', '下面这些都在月租里，不另外收费。', included),
        section('others', '其他服务的价格。', '设备托管、AI 订阅和 Claude 商品，价格都在这里。', others, '#f5f5f7'),
        section('pay', '付款和退款。', '付款方式和退款条件都写在退款规则和服务条款里，下面是要点。', pay),
        faq_block('常见问题。', '#f5f5f7'),
        cta_section('选好芯片，就去配一台。', '一个月起租。有现货的配置，付款后立即开通。', '选配 Mac mini', 'Order.dc.html', '选配 Mac Studio', 'OrderStudio.dc.html'),
        footer(T['zh-CN']['f_note'], [('价格', None)]),
    ])
    js = _script('pricing_script.js').replace('/*PRICES*/null', 'MacyunRT.prices(%s, this)' % json.dumps(script_data()))
    for kind, var in (('Mac mini', 'MINI'), ('Mac Studio', 'STUDIO'), ('desktop', 'DESKTOP')):
        js = js.replace('/*HOST_%s*/null' % var, '%s' % json.dumps(host_price(kind) / 100))
    return page('价格', body, js, height=7600)


# ---------------------------------------------------------------- security and data

def security():
    body = '\n\n'.join([
        NAV,
        hero('安全与数据', '你的 Mac，只归你用', '整台实体机，独享网络，我们不碰你的数据，退租后整盘抹除。下面每一条，都写在服务条款和隐私政策里。', '',
             ('阅读隐私政策', 'Privacy.dc.html'), ('阅读服务条款', 'Terms.dc.html')),
        section('access', '谁能接触你的机器。', '机器在租期内由你完全控制。', rules([
            ('整台机器只给你一个人', '我们出租的是整台实体 Mac，不切分成虚拟机，处理器、内存和硬盘都不和其他用户共享。'),
            ('管理员权限在你手里', '你可以自己安装软件、配置系统、修改密码。开通后，请先修改初始密码。'),
            ('我们不看、不录、不读', '我们不查看、不录制你的屏幕，不记录键盘输入，不读取设备中的文件，也不监控你运行的程序。'),
            ('要登录维护，先问你', '只有在你提出维护请求并明确同意后，工作人员才会登录你的系统，而且只做你要求的操作。'),
        ]), '#f5f5f7'),
        steps_section('数据从开通到退租。', [
            ('交付', '连接信息显示在「我的设备」里，同时发邮件通知你。首次登录先改密码。'),
            ('租期内', '数据只在这台机器的硬盘上，由你自己管理和备份。'),
            ('到期未续费', '设备停止访问，数据保留 [保留天数] 天，期间续费就能恢复使用。'),
            ('保留期结束', '我们抹除整块硬盘、回收设备，之后才会再出租。数据无法恢复。'),
        ], '#fff', '#f5f5f7'),
        network_section('机器'),
        section('account', '账户和付款信息。', '网站只收集提供服务需要的信息。', rules([
            ('只收必要的信息', '邮箱、加密后的密码、你填写的微信或 Telegram 账号、订单信息，以及登录本网站的时间、IP 地址和浏览器类型。'),
            ('不经手你的支付账户', '付款由第三方支付渠道处理。我们只收到支付结果和交易单号，不获取也不保存你的支付宝或银行卡账户信息。'),
            ('不出售你的信息', '个人信息只用于开通、交付、维护服务和客服，不会出售给任何人。'),
            ('保存在哪里，什么时候删除', '账户和订单信息保存在 [数据存储地区] 的服务器上。注销账户后，除法律要求保留的交易记录外，其余信息在 [删除时限] 内删除。'),
        ]) + '<p style="margin-top: 20px; %s">托管的设备，终止托管时原样寄回，我们不保留其中任何数据。</p>' % BODY),
        faq_block('常见问题。', '#f5f5f7'),
        section('you', '你还可以做的几件事。', '下面几项设置只需要几分钟，做完更安心。', rules([
            ('改掉初始密码', '首次登录后立即修改，并为 SSH 配置密钥登录。'),
            ('打开防火墙', '在系统设置里打开 macOS 防火墙，只开放你需要的服务。'),
            ('定期备份', '设备上的数据由你自己备份。重要的代码，推到你自己的仓库。'),
            ('保管好连接信息', 'IP、账号和密码只显示在「我的设备」里。不要发到群里或公开的地方。'),
        ]) + links([('有其他安全方面的问题？咨询客服 ›', 'Support.dc.html')])),
        footer(T['zh-CN']['f_note'], [('安全与数据', None)]),
    ])
    return page('安全与数据', body, script('secfaq'), height=7200)


# ---------------------------------------------------------------- about

def about():
    facts = [('公司', '[公司主体 / 备案号]'), ('机房', '柬埔寨金边'), ('客服邮箱', '[客服邮箱]'), ('即时联系', '[微信 / Telegram 账号]'),
             ('客服时间', '[客服时间]'), ('账户数据存储', '[数据存储地区]'), ('适用法律', '[适用法律]')]
    dl = '''<dl style="margin-top: 44px; max-width: 820px; border-top: 1px solid #d2d2d7">
%s</dl>''' % ''.join('''<div style="display: flex; flex-wrap: wrap; gap: 4px 24px; padding: 18px 0; border-bottom: 1px solid #d2d2d7">
<dt style="flex: 0 0 180px; font-size: 17px; color: #6e6e73">%s</dt>
<dd style="flex: 1 1 280px; font-size: 17px; color: #1d1d1f">%s</dd>
</div>
''' % (k, v) for k, v in facts)
    body = '\n\n'.join([
        NAV,
        hero('我们是谁', '关于 MacYun', '我们在柬埔寨金边运营 Mac 机房，按月出租整台实体 Mac mini 和 Mac Studio，也托管你自己的设备。', '',
             ('选配 Mac mini', 'Order.dc.html'), ('联系我们', 'Support.dc.html')),
        section('what', '我们做什么。', '四项服务，都可以在这个网站上直接下单。', tiles([
            ('Mac 租用', 'Mac mini 和 Mac Studio 实体机按月租用。每台配独享家庭宽带和独立 IP，电费和网络全含。'),
            ('设备托管', '把你自己的 Mac 或台式电脑寄到金边机房，由我们上架、接电接网和看护。'),
            ('AI 订阅代开通', '租 Mac 时可以加购 Claude 订阅，由我们在你租用的设备上开通。'),
            ('Claude 代开和成品号', '单独销售 Claude 会员代开和成品账号，不租机器也能买。'),
        ]), '#f5f5f7'),
        section('how', '我们怎么做。', '这几条原则，决定了我们怎么提供服务。', rules([
            ('只出租整台实体机', '不把一台机器切成虚拟机分给多人。'),
            ('不碰你的数据', '不查看屏幕、不记录键盘、不读取文件。需要登录维护时，先征得你的同意。'),
            ('价格写清楚', '页面上的月租就是全部费用，电费和网络不另收。每一项升级的价格，和同行的对比，都公开在网站上。'),
            ('我们提供机器和开通服务', '我们是独立商家，和 Apple、Anthropic 没有关联。AI 服务的功能、可用地区和账户限制由服务商决定，使用时需要遵守它们的条款。'),
        ]) + links([('查看价格 ›', 'Pricing.dc.html'), ('安全与数据 ›', 'Security.dc.html'), ('云 Mac 服务商对比 ›', 'Providers.dc.html')])),
        section('company', '公司信息。', '下面是我们的公司和联系方式。条款和政策的全文，见页面底部的链接。', dl + links([
            ('服务条款 ›', 'Terms.dc.html'), ('隐私政策 ›', 'Privacy.dc.html'), ('退款规则 ›', 'Refund.dc.html'), ('代理合作 ›', 'Partners.dc.html')]), '#f5f5f7'),
        cta_section('看看我们的 Mac。', '一个月起租。有现货的配置，付款后立即开通。', '选配 Mac mini', 'Order.dc.html', '选配 Mac Studio', 'OrderStudio.dc.html'),
        footer(T['zh-CN']['f_note'], [('关于我们', None)]),
    ])
    return page('关于我们', body, height=5200)
