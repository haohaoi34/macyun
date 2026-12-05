# The one list of pages: canvas artboard, URL path on the live site, whether search engines may index it, SEO key.
from . import marketing, flow, legal, developers, cards, guestpage

# name, canvas title, template function, URL path, indexable, key of title/description in the language files, row on the canvas
PAGES = [
    ('Main', '首页', marketing.home, '', True, 'home', 0),
    ('MacMini', 'Mac mini', marketing.mac_mini, 'mac-mini/', True, 'mini', 0),
    ('MacStudio', 'Mac Studio', marketing.mac_studio, 'mac-studio/', True, 'studio', 0),
    ('Hosting', '设备托管', marketing.hosting, 'hosting/', True, 'hosting', 0),
    ('Support', '技术支持', marketing.support, 'support/', True, 'support', 0),
    ('Developers', 'API 文档', developers.developers, 'developers/', True, 'developers', 0),
    ('Partners', '代理合作', marketing.partners, 'partners/', True, 'partners', 0),
    ('Cards', 'Claude 代开', cards.catalog, 'cards/', True, 'cards', 0),
    ('Order', '自选配置 · Mac mini', lambda: flow.order('Mac mini', '自选配置', 3600), 'configure/mac-mini/', True, 'cfg_mini', 1),
    ('OrderStudio', '自选配置 · Mac Studio', lambda: flow.order('Mac Studio', '自选配置 Mac Studio', 3700), 'configure/mac-studio/', True, 'cfg_studio', 1),
    ('HostingApply', '申请托管', flow.hosting_apply, 'hosting/apply/', False, 'apply', 1),
    ('Pay', '订单详情', flow.pay, 'orders/', False, 'pay', 1),
    ('CardBuy', '商品页', cards.buy, 'cards/buy/', False, 'cardbuy', 1),
    ('CardOrder', '商品订单', cards.order, 'cards/order/', False, 'cardorder', 1),
    ('GuestOrder', '订单状态', guestpage.status, 'order-status/', False, 'gorder', 1),
    ('Account', '我的设备', flow.account, 'account/', False, 'account', 1),
    ('Login', '登录', lambda: flow.auth('login'), 'login/', False, 'login', 1),
    ('Register', '注册', lambda: flow.auth('register'), 'register/', False, 'register', 1),
    ('Terms', '服务条款', legal.terms, 'legal/terms/', True, 'terms', 2),
    ('Privacy', '隐私政策', legal.privacy, 'legal/privacy/', True, 'privacy', 2),
    ('Refund', '退款规则', legal.refund, 'legal/refund/', True, 'refund', 2),
]
LEGAL = ('Terms', 'Privacy', 'Refund')
PATH = {p[0]: p[3] for p in PAGES}


def templates():
    return {p[0]: p[2]() for p in PAGES}
