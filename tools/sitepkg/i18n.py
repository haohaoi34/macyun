# Languages of the site and the Chinese source strings of the shared chrome and the home page.
# Every other language is written by hand in tools/l10n/<lang>.tsv and applied by sitepkg/l10n.py.

# code, hreflang / <html lang>, URL directory, native name, canvas artboard of the home page, og:locale
LANGS = [
    ('zh-CN', 'zh-Hans', '/zh-cn/', '简体中文', 'Main', 'zh_CN'),
    ('zh-TW', 'zh-Hant', '/zh-tw/', '繁體中文', 'Home-zh-tw', 'zh_TW'),
    ('en', 'en', '/en/', 'English', 'Home-en', 'en_US'),
    ('ja', 'ja', '/ja/', '日本語', 'Home-ja', 'ja_JP'),
    ('ko', 'ko', '/ko/', '한국어', 'Home-ko', 'ko_KR'),
    ('es', 'es', '/es/', 'Español', 'Home-es', 'es_ES'),
    ('fr', 'fr', '/fr/', 'Français', 'Home-fr', 'fr_FR'),
    ('de', 'de', '/de/', 'Deutsch', 'Home-de', 'de_DE'),
    ('pt', 'pt', '/pt/', 'Português', 'Home-pt', 'pt_BR'),
    ('ru', 'ru', '/ru/', 'Русский', 'Home-ru', 'ru_RU'),
]
CODES = [l[0] for l in LANGS]
HREFLANG = {l[0]: l[1] for l in LANGS}
DIR = {l[0]: l[2] for l in LANGS}
NATIVE = {l[0]: l[3] for l in LANGS}
HOME = {l[0]: l[4] for l in LANGS}
OG = {l[0]: l[5] for l in LANGS}

T = {'zh-CN': {
    'nav_hosting': '设备托管', 'nav_support': '技术支持', 'nav_devices': '我的设备', 'nav_login': '登录', 'nav_lang_label': '选择语言',
    'h1': '独享裸金属 Mac mini 与 Mac Studio，按月租赁',
    'h1_sub': '柬埔寨金边机房里的物理机，不是虚拟机。每台云 Mac 都配独享家庭宽带和独立 IP，可以当作你自己的 Mac 云服务器。',
    'mini_tag': '一整台，按月租。', 'studio_tag': '专业级算力，随租随用。', 'hosting_tag': '自己的电脑，也能住进机房。',
    'more': '进一步了解', 'rent': '租用', 'apply': '申请托管',
    'net_title': '独享千兆宽带，独立 IP。', 'net_tag': '每台机器单独一条线路、一个地址，不与别人共用。',
    'net_k1': '宽带', 'net_v1': '每台一条，独享', 'net_k2': 'IP 地址', 'net_v2': '每台一个，独立', 'net_k3': '机房', 'net_v3': '柬埔寨金边',
    'ai_title': 'AI 订阅', 'ai_tag': 'ChatGPT、Claude、Gemini，租 Mac 时一起开通。', 'configure': '去选配',
    'ph_mini': 'Mac mini 正面', 'ph_studio': 'Mac Studio 正面', 'ph_dc': '金边机房实景', 'ph_hint': '实拍照片位置 · 建议 {size}',
    'f_note': '价格为月租，含电费与网络；可选配置与价格以下单页显示为准。',
    'f_rent': '租用', 'f_host': '托管', 'f_account': '账户', 'f_register': '注册', 'f_support': '支持', 'f_guide': '连接指南', 'f_contact': '联系客服',
    'f_legal': '条款', 'f_terms': '服务条款', 'f_privacy': '隐私政策', 'f_refund': '退款规则',
    'f_disclaimer': 'macyun 是独立运营的商家，与 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌均没有关联，也未获其认可或赞助。文中的产品名称与商标归各自所有者所有。',
    'f_entity': '[公司主体 / 备案号]', 'crumbs_label': '面包屑导航',
}}
