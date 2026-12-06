# Shared chrome and building blocks for every page of the site.
# Every page gets the same stylesheet, global navigation and footer from here, so they cannot drift apart.

W = 'max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box'   # the one content container

_NAV_FOLD = '''{H} .gn-in{min-height:48px}
{H}.mb-nav-ready .gn-menu{display:inline-flex}
{H}.mb-nav-ready:not(.gn-open) .gn-list{display:none}
{H}.gn-open{overflow:hidden}
{H}.gn-open .gn{position:fixed;top:0;right:0;bottom:0;left:0;z-index:100;overflow-y:auto;background:#fbfbfd;-webkit-backdrop-filter:none;backdrop-filter:none;border-bottom:0}
{H}.gn-open .gn-in{flex-wrap:wrap;align-content:flex-start}
{H}.gn-open .gn-list{display:block;width:100%;padding:18px 26px 48px;box-sizing:border-box}
{H}.gn-open .gn-links,{H}.gn-open .gn-acct{flex-direction:column;align-items:flex-start;gap:0}
{H}.gn-open .gn-links a{min-height:52px;font-size:28px;font-weight:600;letter-spacing:-.01em;line-height:1.14;opacity:1;white-space:normal}
{H}.gn-open .gn-new{margin-left:10px;padding:3px 9px 4px;font-size:12px}
{H}.gn-open .gn-acct{margin-top:30px}
{H}.gn-open .gn-acct a{font-size:17px;font-weight:600;color:#333336;opacity:1}
{H}.gn-open .gn-menu span:before{transform:translateY(3.25px) rotate(45deg)}
{H}.gn-open .gn-menu span:after{transform:translateY(-3.25px) rotate(-45deg)}'''
_NAV_ME = '''{H}.gn-open .gn-me-btn{display:none}
{H}.gn-open .gn-me-menu{display:block;position:static;min-width:0;padding:0;background:none;box-shadow:none}
{H}.gn-open .gn-me-mail{padding:0 0 10px;border:0;font-size:14px}
{H}.gn-open .gn .gn-me-menu a,{H}.gn-open .gn-me-menu button{min-height:44px;padding:0;font-size:17px;font-weight:600;color:#333336}
{H}.gn-open .gn-me-menu .gn-out{border:0;color:#0066cc}'''

CSS = '''body{margin:0;font-family:"SF Pro SC","SF Pro Text","PingFang SC",-apple-system,BlinkMacSystemFont,"Helvetica Neue","Microsoft YaHei",Arial,sans-serif;color:#1d1d1f;background:#fff;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
h1,h2,h3,h4,p,ul,ol,dl,dd{margin:0;padding:0}
a{color:#0066cc;text-decoration:none}a:hover{text-decoration:underline}
nav a{color:#1d1d1f;opacity:.82;display:inline-flex;align-items:center;min-height:44px}
nav a:hover{opacity:1;text-decoration:none}
footer a{color:#424245}
.vh{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
footer div>a{display:flex;align-self:flex-start;align-items:center;min-height:28px}
main p a:not([class]),main label a:not([class]){text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:.2em}
.skip-content{position:absolute;top:8px;inset-inline-start:8px;z-index:110;padding:10px 16px;background:#fff;border:2px solid #0066cc;transform:translateY(-200%)}
.skip-content:focus{transform:none}
#main:focus{outline:none}
.config-summary dt{flex:0 1 auto!important;min-width:0;overflow-wrap:anywhere}
.config-summary dd{min-width:0;overflow-wrap:anywhere}
a.btn,a.btn2,button.btn,button.btn2{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 22px;border-radius:980px;font-size:17px;box-sizing:border-box}
a.btn,button.btn{background:#0071e3;color:#fff;border:0}a.btn:hover,button.btn:hover{text-decoration:none;background:#0077ed}
a.btn2,button.btn2{border:1px solid #0071e3;color:#0066cc;background:transparent}a.btn2:hover,button.btn2:hover{text-decoration:none;background:#0071e3;color:#fff}
a.btn2.dk:not(:hover){border-color:#2997ff;color:#2997ff}
a.btn:active,button.btn:active{background:#006edb}a.btn2:active,button.btn2:active{background:#006edb;border-color:#006edb;color:#fff}
a.btn,a.btn2,button.btn,button.btn2{transition:background-color .1s linear,border-color .1s linear,color .1s linear}
a.btn.lg,button.btn.lg{display:flex;width:100%;min-height:56px;border-radius:12px}
button.btn:disabled,button.btn2:disabled{opacity:.45}
button{font:inherit;color:inherit;cursor:pointer;transition:box-shadow .15s}
button:disabled{cursor:not-allowed}
input,textarea{font:inherit;color:inherit}
:focus-visible{outline:4px solid rgba(0,113,227,.6);outline-offset:1px}
@media(min-width:900px){.stick{position:sticky;top:24px}}
@media(max-width:734px){.dt table{min-width:0!important}.dt thead{display:none}.dt tr{display:block;border-top:1px solid #d2d2d7;padding:14px 0}.dt td{display:block;border-top:0!important;padding:0 0 4px!important;white-space:normal!important}.dt td:first-child{font-weight:600}.dt td.dt-tag{display:inline-block;margin-top:6px;padding:2px 8px!important;border-radius:6px;background:#e8e8ed;font-size:12px}}
.gn{position:relative;z-index:20;background:rgba(251,251,253,.8);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);border-bottom:1px solid rgba(0,0,0,.08)}
.gn-in{display:flex;align-items:center;justify-content:space-between;gap:0 24px;min-height:44px;font-size:12px;letter-spacing:-.01em}
nav a.gn-logo{gap:7px;flex:none;font-size:19px;font-weight:600;letter-spacing:-.01em;opacity:1;white-space:nowrap}
.gn-logo img{display:block;width:30px;height:30px;flex:none}
.gn-list{display:contents}
.gn-links{display:flex;align-items:center;gap:0 40px}
.gn-acct{display:flex;align-items:center;gap:0 26px}
.gn-links a,.gn-acct a,.gn-me-btn{white-space:nowrap}
.gn-new{margin-left:6px;padding:1px 6px 2px;border-radius:980px;background:#fff1e0;color:#843400;font-size:11px;font-weight:600;letter-spacing:0;line-height:1.3;white-space:nowrap}
.gn a.gn-lang{gap:6px}
.gn-menu{display:none;align-items:center;justify-content:center;width:44px;height:44px;margin-right:-12px;padding:0;background:none;border:0;color:#1d1d1f}
.gn-menu span{position:relative;display:block;width:18px;height:12px}
.gn-menu span:before,.gn-menu span:after{content:"";position:absolute;left:0;width:18px;height:1.5px;border-radius:1px;background:currentColor;transition:transform .24s ease}
.gn-menu span:before{top:2px}.gn-menu span:after{bottom:2px}
@media(max-width:1068px){.gn-links{gap:0 26px}.gn-acct{gap:0 18px}}
@media(max-width:833px){
@@FOLD1@@
html:not(.mb-nav-ready) .gn-in,html:not(.mb-nav-ready) .gn-links,html:not(.mb-nav-ready) .gn-acct{flex-wrap:wrap}
.ln-note{display:none}
.acct-tabs{flex-wrap:nowrap!important;gap:0 26px!important;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.acct-tabs::-webkit-scrollbar{display:none}
.acct-tabs>button{flex:none;white-space:nowrap}
.ph-stage{min-height:300px!important}
.ph-box{height:clamp(200px,52vw,380px)!important}
}
@media(max-width:833px) and (prefers-reduced-motion:no-preference){html.gn-open .gn-list{animation:gn-in .32s ease both}}
@media(prefers-reduced-motion:no-preference){html.gn-fold.gn-open .gn-list{animation:gn-in .32s ease both}}
@@FOLD2@@
@keyframes gn-in{from{opacity:0;transform:translateY(-10px)}to{opacity:1;transform:none}}
.ff{position:relative;display:block;min-width:0}
.ff>input,.ff>textarea{display:block;width:100%;margin:0;box-sizing:border-box;border:1px solid #86868b;border-radius:12px;background:#fff;font-size:17px;color:#1d1d1f;-webkit-appearance:none;appearance:none}
.ff>input{height:56px;padding:18px 16px 0;line-height:1.24}
.ff>textarea{min-height:112px;padding:27px 16px 12px;line-height:1.47;resize:vertical}
.ff>label{position:absolute;left:17px;right:17px;top:18px;font-size:17px;line-height:1.24;color:#6e6e73;pointer-events:none;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;transition:top .125s ease-in,font-size .125s ease-in,padding .125s ease-in}
.ff>textarea+label{left:1px;right:16px;top:1px;padding:17px 16px 2px;border-radius:11px 0 0 0;background:#fff}
.ff>input:focus+label,.ff>input:not(:placeholder-shown)+label{top:10px;font-size:12px;line-height:1.34}
.ff>input:-webkit-autofill+label{top:10px;font-size:12px;line-height:1.34}
.ff>input:autofill+label{top:10px;font-size:12px;line-height:1.34}
.ff>textarea:focus+label,.ff>textarea:not(:placeholder-shown)+label{padding-top:9px;font-size:12px;line-height:1.34}
.ff>input::placeholder,.ff>textarea::placeholder{color:transparent;opacity:1}
.ff>input:focus::placeholder,.ff>textarea:focus::placeholder{color:#86868b}
.ff>input:focus,.ff>textarea:focus{outline:0;border-color:#0071e3;box-shadow:0 0 0 4px rgba(0,125,250,.6)}
.ff.fit{min-width:auto;max-width:100%}
.ff-size{display:block;height:0;overflow:hidden;visibility:hidden;white-space:nowrap;font-size:17px;line-height:1.24;padding:0 18px}
.ff-row{display:flex;flex-wrap:wrap;gap:10px}
.ff-row>.ff{flex:999 1 0}
.ff-row>button{flex:1 1 auto;height:56px;padding:0 18px;background:#fff;border:1px solid #0071e3;border-radius:12px;color:#0066cc;font-size:14px;white-space:nowrap}
.ff-row>button:hover:not(:disabled){background:#0071e3;color:#fff}
.ff-row>button:disabled{opacity:.45}
.ff.has-btn>input{padding-right:76px}.ff.has-btn>label{right:76px}
.ff>button{position:absolute;right:6px;top:6px;height:44px;padding:0 12px;background:none;border:0;color:#0066cc;font-size:14px}
.ff-box{position:relative;height:56px;border:1px solid #86868b;border-radius:12px;background:#fff;box-sizing:border-box;min-width:0}
.ff-cap{position:absolute;left:17px;top:10px;font-size:12px;line-height:1.34;color:#6e6e73}
.ff-val{position:absolute;left:17px;top:27px;font-size:17px;line-height:1.24;font-variant-numeric:tabular-nums;white-space:nowrap}
.ff-ctl{position:absolute;right:4px;top:5px;display:flex}
.ff-ctl button{width:44px;height:44px;padding:0;background:none;border:0;border-radius:50%;font-size:22px;line-height:1;color:#0066cc}
.bb{position:fixed;left:0;right:0;bottom:0;z-index:15;background:rgba(255,255,255,.88);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);border-top:1px solid rgba(0,0,0,.12);padding-bottom:env(safe-area-inset-bottom);visibility:hidden;transform:translateY(100%);transition:transform .3s cubic-bezier(.4,0,.6,1),visibility 0s .3s}
html.bb-on .bb{visibility:visible;transform:none;transition:transform .3s cubic-bezier(.4,0,.6,1)}
.bb-in{display:flex;align-items:center;justify-content:space-between;gap:10px 24px;min-height:64px}
.bb-cfg{flex:1 1 auto;min-width:0;font-size:14px;line-height:1.43;color:#6e6e73;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bb-buy{flex:none;display:flex;align-items:center;gap:18px}
.bb-price{font-size:17px;font-weight:600;line-height:1.24;font-variant-numeric:tabular-nums;white-space:nowrap}
.bb-price span{font-size:12px;font-weight:400;color:#6e6e73}
.bb a.btn{min-height:36px;padding:0 16px;font-size:14px}
@media(max-width:833px){.bb-cfg{display:none}.bb-buy{flex:1 1 auto;justify-content:space-between;min-width:0;flex-wrap:wrap}.bb-in{min-height:60px}}
html.bb-on{scroll-padding-bottom:100px}
@media(prefers-reduced-motion:reduce){.bb,html.bb-on .bb{transition:none}.ff>label{transition:none}}
@media(prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}
.rv-wait{opacity:0;transform:translateY(28px)}
.rv-go{transition:opacity .9s cubic-bezier(.25,.1,.25,1),transform .9s cubic-bezier(.25,.1,.25,1)}}
.ph-stage[data-product="Mac Studio"] .for-mini,.ph-stage:not([data-product="Mac Studio"]) .for-studio{display:none}
.gn-me{position:relative;display:none}
html.mb-in .gn-me{display:block}
html.mb-in .gn-login,html.mb-in .gn-dev{display:none}
.gn-me-btn{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0;background:none;border:0;color:#1d1d1f;font-size:12px;opacity:.82}
.gn-me-btn:hover{opacity:1}
.gn-av{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:50%;background:#1d1d1f;color:#fff;font-size:11px;font-weight:600;line-height:1;text-transform:uppercase}
.gn-me-btn svg{transition:transform .2s}
html.gn-me-open .gn-me-btn svg{transform:rotate(180deg)}
.gn-me-menu{display:none;position:absolute;right:-10px;top:calc(100% + 2px);min-width:232px;padding:6px;background:#fff;border-radius:14px;box-shadow:0 12px 40px rgba(0,0,0,.14),0 0 0 1px rgba(0,0,0,.06);z-index:30;box-sizing:border-box}
html.gn-me-open .gn-me-menu{display:block}
.gn-me-mail{margin:0 0 4px;padding:10px 12px 12px;border-bottom:1px solid #e8e8ed;font-size:12px;line-height:1.33;color:#6e6e73;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.gn .gn-me-menu a,.gn-me-menu button{display:flex;align-items:center;width:100%;min-height:36px;padding:0 12px;border-radius:8px;font-size:14px;color:#1d1d1f;opacity:1;background:none;border:0;text-align:left;box-sizing:border-box}
.gn .gn-me-menu a:hover,.gn-me-menu button:hover{background:#f5f5f7;text-decoration:none}
.gn-me-menu .gn-out{margin-top:4px;border-top:1px solid #e8e8ed;border-radius:0 0 8px 8px;color:#0066cc}
@media(max-width:833px){@@ME1@@}
@@ME2@@
.cs-fab{position:fixed;bottom:max(20px,calc(env(safe-area-inset-bottom) + 12px));right:max(20px,env(safe-area-inset-right));z-index:19;display:inline-flex;align-items:center;gap:8px;height:56px;padding:0 24px 0 20px;border-radius:980px;background:rgba(255,255,255,.92);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);box-shadow:0 0 0 1px rgba(0,0,0,.08),0 8px 28px rgba(0,0,0,.14);color:#1d1d1f;font-size:17px;font-weight:600;line-height:1;white-space:nowrap;opacity:1;transition:box-shadow .2s,transform .3s cubic-bezier(.4,0,.6,1)}
html.bb-on .cs-fab{transform:translateY(calc(-1 * var(--cs-bb,64px) - 4px))}
.cs-fab svg{flex:none;color:#0071e3}
.cs-fab:hover{text-decoration:none;box-shadow:0 0 0 1px rgba(0,0,0,.12),0 10px 32px rgba(0,0,0,.2)}
@media(max-width:833px){.cs-fab{height:52px;padding:0 20px 0 17px;font-size:16px}}
.cs-fab:focus-visible{outline:2px solid #0071e3;outline-offset:3px}
html.gn-open .cs-fab{display:none}
@media print{.cs-fab{display:none}}
.cmp-k{width:150px}
@media(max-width:600px){.cmp-k{width:92px;font-size:12px}}
.cmp-nav{display:flex;width:max-content;max-width:none;margin:0 auto;padding:0 22px;gap:0 26px;list-style:none;white-space:nowrap;font-size:14px}'''
CSS = (CSS.replace('@@FOLD1@@', _NAV_FOLD.replace('{H}', 'html')).replace('@@FOLD2@@', _NAV_FOLD.replace('{H}', 'html.gn-fold'))
       .replace('@@ME1@@', _NAV_ME.replace('{H}', 'html')).replace('@@ME2@@', _NAV_ME.replace('{H}', 'html.gn-fold')))

ICONS = {
    'down': '<path d="m6 9 6 6 6-6"/>',
    'bolt': '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    'box': '<rect x="3" y="8" width="18" height="8" rx="2.5"/><path d="M7 12h.01M17 12h.01"/>',
    'tower': '<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M10 6.5h4M10 9.5h4M12 17.5h.01"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'wrench': '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18v3h3l6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2-2z"/>',
    'calendar': '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    'chat': '<path d="M4 5h16v11H9l-5 4z"/>',
    'home': '<path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 10v9.5h13V10"/><path d="M9 15.2a4.3 4.3 0 0 1 6 0M10.6 17.2a2 2 0 0 1 2.8 0"/>',
    'globe': '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z"/>',
    'screen': '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    'terminal': '<rect x="2.5" y="4" width="19" height="16" rx="3"/><path d="m7 10 3 2.5L7 15M13 15h4"/>',
    'devices': '<rect x="2.5" y="5" width="13" height="10" rx="2"/><rect x="16" y="9" width="5.5" height="10" rx="1.5"/><path d="M6 19h6"/>',
    'key': '<circle cx="8" cy="14" r="4"/><path d="m11 11 8-8M16 6l2.5 2.5M14 8l2 2"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m4 7.5 8 6 8-6"/>',
    'ticket': '<path d="M4 6h16v4a2 2 0 0 0 0 4v4H4v-4a2 2 0 0 0 0-4z"/><path d="M14 6v12"/>',
    'spark': '<path d="M12 3v5M12 16v5M3 12h5M16 12h5M6 6l3 3M15 15l3 3M18 6l-3 3M9 15l-3 3"/>',
    'rack': '<rect x="4" y="3" width="16" height="18" rx="2.5"/><path d="M4 9h16M4 15h16M7.5 6h.01M7.5 12h.01M7.5 18h.01M11 6h5.5M11 12h5.5M11 18h5.5"/>',
    'image': '<rect x="3" y="5" width="18" height="14" rx="2.5"/><circle cx="9" cy="10" r="1.6"/><path d="m5 17 5-4.5 3.5 3 2.5-2 3 3.5"/>',
    'send': '<path d="M21 3 3 10.4l7.3 2.9L13.6 21z"/><path d="m21 3-10.7 10.3"/>',
}


def icon(name, size=44, color='#1d1d1f', width='1.3'):
    return ('<svg aria-hidden="true" width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round" stroke-linejoin="round">%s</svg>') % (size, size, color, width, ICONS[name])


import re
from .i18n import T, LANGS

ICONS['lang'] = ICONS['globe']


def brand_link(href):
    return '<a class="gn-logo" href="%s"><img src="@@BRAND_MARK@@" srcset="@@BRAND_SRCSET@@" width="30" height="30" alt="">MacYun</a>' % href


def nav():
    """Global navigation. Every item opens its own page; the last one opens the language page.
    On phones the links fold into a menu that site.js opens full screen, the way apple.com does."""
    t = T['zh-CN']
    return '''<nav class="gn" aria-label="主导航">
<div class="gn-in" style="@@W@@">
@@BRAND_LINK@@
<button type="button" class="gn-menu" aria-expanded="false" aria-controls="gn-list" aria-label="菜单"><span></span></button>
<div class="gn-list" id="gn-list">
<div class="gn-links">
<a href="MacMini.dc.html">Mac mini</a>
<a href="MacStudio.dc.html">Mac Studio</a>
<a href="Hosting.dc.html">@@HOSTING@@</a>
<a href="Cards.dc.html"><!--k:nav_shop--><span class="gn-new">新</span></a>
<a href="Partners.dc.html">代理合作</a>
</div>
<div class="gn-acct">
<a class="gn-dev" href="Account.dc.html">@@DEVICES@@</a>
<a class="gn-login" href="Login.dc.html">@@LOGIN@@</a>
<div class="gn-me">
<button type="button" class="gn-me-btn" aria-expanded="false" aria-controls="gn-me-menu" aria-label="账户菜单"><span class="gn-av" aria-hidden="true"></span>@@DOWN@@</button>
<div class="gn-me-menu" id="gn-me-menu">
<p class="gn-me-mail"></p>
<a href="Account.dc.html?tab=overview">账户概览</a>
<a href="Account.dc.html?tab=devices">我的设备</a>
<a href="Account.dc.html?tab=orders">订单记录</a>
<a href="Account.dc.html?tab=orders#cards"><!--k:shop_orders--></a>
<a href="Account.dc.html?tab=balance">余额</a>
<a href="Account.dc.html?tab=tickets">工单</a>
<a href="Account.dc.html?tab=settings">账户设置</a>
<button type="button" class="gn-out">退出登录</button>
</div>
</div>
<a class="gn-lang" href="Language.dc.html">@@GLOBE@@<!--k:lang_name--> <span class="vh">@@LANGLABEL@@</span></a>
</div>
</div>
</div>
</nav>'''.replace('@@W@@', W) \
        .replace('@@BRAND_LINK@@', brand_link('Main.dc.html')) \
        .replace('@@HOSTING@@', t['nav_hosting']).replace('@@SUPPORT@@', t['nav_support']).replace('@@DEVICES@@', t['nav_devices']) \
        .replace('@@LOGIN@@', t['nav_login']).replace('@@LANGLABEL@@', t['nav_lang_label']) \
        .replace('@@GLOBE@@', icon('lang', 15, 'currentColor', '1.6')).replace('@@DOWN@@', icon('down', 12, 'currentColor', '2')) \
        + support_button()


def support_button():
    """The support button that floats at the bottom right of every page (on the configurator it rises above the bar
    with the price and 继续 while that bar shows): it opens the support Telegram from site.config.json
    (business.telegram). No username, no button."""
    from . import biz
    name = str(biz.config().get('telegram') or '').strip().lstrip('@')
    if not re.fullmatch(r'[A-Za-z0-9_]{4,32}', name):
        return ''
    return ('\n<a class="cs-fab" href="https://t.me/%s" target="_blank" rel="noopener" aria-label="在 Telegram 上联系客服">%s<span>客服</span></a>'
            % (name, icon('send', 22, 'currentColor', '1.8')))


NAV = nav()


def local_nav(title, note, cta, href):
    """Second bar on product pages: the product's name, its starting price and one action that opens another page."""
    return '''<nav class="ln" aria-label="本页导航" style="position: sticky; top: 0; z-index: 5; background: rgba(255,255,255,0.88); backdrop-filter: saturate(180%) blur(20px); -webkit-backdrop-filter: saturate(180%) blur(20px); border-bottom: 1px solid rgba(0,0,0,0.12)">
<div style="@@W@@; min-height: 52px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 24px">
<p style="font-size: 21px; font-weight: 600; line-height: 1.19">@@TITLE@@</p>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 0 18px; font-size: 13px">
<span class="ln-note" style="color: #6e6e73">@@NOTE@@</span>
<a href="@@HREF@@" style="opacity: 1"><span style="display: inline-flex; align-items: center; height: 28px; padding: 0 14px; border-radius: 980px; background: #0071e3; color: #fff">@@CTA@@</span></a>
</div>
</div>
</nav>'''.replace('@@W@@', W).replace('@@TITLE@@', title).replace('@@NOTE@@', note).replace('@@CTA@@', cta).replace('@@HREF@@', href)


def footer(note='', crumbs=None):
    """Shared footer: optional footnote, breadcrumb, site directory, legal line and the language link. The blog link
    (data-blog-link) stays only in languages that have articles (site_build.py)."""
    t = T['zh-CN']
    home = 'Main.dc.html'
    conf = '自选配置'
    note_html = ('<p style="padding-bottom: 16px">%s</p>\n' % note) if note else ''
    crumb_html = ''
    if crumbs:
        items = ['<li><a href="%s" style="display: inline-flex; align-items: center; min-height: 44px">MacYun</a></li>' % home]
        for label, href in crumbs:
            items.append('<li aria-hidden="true" style="color: #86868b">›</li>')
            items.append('<li><a href="%s" style="display: inline-flex; align-items: center; min-height: 44px">%s</a></li>' % (href, label) if href
                         else '<li aria-current="page" style="color: #1d1d1f">%s</li>' % label)
        crumb_html = ('<ol aria-label="%s" style="list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; '
                      'border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px">%s</ol>\n') % (t['crumbs_label'], ''.join(items))
    elif note:
        crumb_html = '<div style="border-top: 1px solid #d2d2d7; margin-bottom: 22px"></div>\n'
    col = 'display: flex; flex-direction: column; gap: 0'      # each link is at least 28px tall: easy to tap
    head = 'font-weight: 600; color: #1d1d1f; margin-bottom: 4px'
    return '''<footer style="background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73">
<div style="@@W@@; padding-top: 22px; padding-bottom: 26px">
@@NOTE@@@@CRUMBS@@<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(124px, 100%), 1fr)); gap: 26px 24px">
<div style="@@COL@@"><p style="@@HEAD@@">@@RENT@@</p><a href="MacMini.dc.html">Mac mini</a><a href="MacStudio.dc.html">Mac Studio</a><a href="Compare.dc.html">比较机型</a><a href="Providers.dc.html">云 Mac 服务商对比</a><a href="Pricing.dc.html">价格</a><a href="Order.dc.html">@@CONF@@</a></div>
<div style="@@COL@@"><p style="@@HEAD@@">使用场景</p><a href="UseClaude.dc.html">Claude Code 远程开发</a><a href="UseIOS.dc.html">iOS 开发与 CI</a><a href="UseAuto.dc.html">7×24 自动化</a></div>
<div style="@@COL@@"><p style="@@HEAD@@">@@HOST@@</p><a href="Hosting.dc.html">@@HOSTING@@</a><a href="HostingApply.dc.html">@@APPLY@@</a></div>
<div style="@@COL@@"><p style="@@HEAD@@"><!--k:nav_shop--></p><a href="Cards.dc.html">全部商品</a><a href="Account.dc.html?tab=orders#cards">我的订单</a></div>
<div style="@@COL@@"><p style="@@HEAD@@">@@ACCOUNT@@</p><a href="Account.dc.html">@@DEVICES@@</a><a href="Login.dc.html">@@LOGIN@@</a><a href="Register.dc.html">@@REGISTER@@</a></div>
<div style="@@COL@@"><p style="@@HEAD@@">@@SUPPORTH@@</p><a href="Support.dc.html">@@SUPPORT@@</a><a href="Support.dc.html">@@GUIDE@@</a><a href="Support.dc.html">@@CONTACT@@</a><a href="Developers.dc.html">API 文档</a><a href="Partners.dc.html">代理合作</a><a href="About.dc.html">关于我们</a><a href="@@BLOG_HREF@@" data-blog-link><!--k:blog.nav--></a></div>
<div style="@@COL@@"><p style="@@HEAD@@">@@LEGAL@@</p><a href="Terms.dc.html">@@TERMS@@</a><a href="Privacy.dc.html">@@PRIVACY@@</a><a href="Refund.dc.html">@@REFUND@@</a><a href="Security.dc.html">安全与数据</a></div>
</div>
<p style="margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7">@@DISCLAIMER@@</p>
<div style="margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px">
<p>© 2026 MacYun · @@ENTITY@@</p>
<a href="Language.dc.html" style="display: inline-flex; align-items: center; gap: 6px; min-height: 44px">@@GLOBE@@<!--k:lang_name--> <span class="vh">@@LANGLABEL@@</span></a>
</div>
</div>
</footer>'''.replace('@@W@@', W).replace('@@NOTE@@', note_html).replace('@@CRUMBS@@', crumb_html).replace('@@COL@@', col).replace('@@HEAD@@', head) \
        .replace('@@RENT@@', t['f_rent']).replace('@@CONF@@', conf).replace('@@HOSTING@@', t['nav_hosting']).replace('@@HOST@@', t['f_host']).replace('@@APPLY@@', t['apply']) \
        .replace('@@ACCOUNT@@', t['f_account']).replace('@@DEVICES@@', t['nav_devices']).replace('@@LOGIN@@', t['nav_login']).replace('@@REGISTER@@', t['f_register']) \
        .replace('@@SUPPORTH@@', t['f_support']).replace('@@SUPPORT@@', t['nav_support']).replace('@@GUIDE@@', t['f_guide']).replace('@@CONTACT@@', t['f_contact']) \
        .replace('@@LEGAL@@', t['f_legal']).replace('@@TERMS@@', t['f_terms']).replace('@@PRIVACY@@', t['f_privacy']).replace('@@REFUND@@', t['f_refund']) \
        .replace('@@DISCLAIMER@@', t['f_disclaimer']).replace('@@ENTITY@@', t['f_entity']).replace('@@LANGLABEL@@', t['nav_lang_label']) \
        .replace('@@GLOBE@@', icon('lang', 14, 'currentColor', '1.6'))


def photo(label, size, height, tone='light', radius=28, hint='实拍照片位置 · 建议 {size}', slot=''):
    """A slot for a real photograph. tone: light (on white), white (on grey), dark (on black).
    The design file shows a dashed placeholder with the size to shoot; the site build puts tools/photos/<slot>.jpg here
    when the photograph exists, and a finished-looking panel without the shooting note when it does not."""
    bg, line, ink = {'light': ('#f5f5f7', '#c7c7cc', '#6e6e73'), 'white': ('#fff', '#c7c7cc', '#6e6e73'), 'dark': ('#1d1d1f', '#48484a', '#a1a1a6')}[tone]
    return ('<div class="ph ph-box" data-photo="%s" data-size="%s" data-tone="%s" role="img" aria-label="%s" style="height: %dpx; border-radius: %dpx; background: %s; border: 1px dashed %s; box-sizing: border-box; '
            'display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; text-align: center; padding: 16px">'
            '%s<p style="font-size: 14px; font-weight: 600; line-height: 1.43; color: %s">%s</p>'
            '<p class="ph-hint" style="font-size: 12px; line-height: 1.33; color: %s">%s</p></div>') % (
        slot, size, tone, label, height, radius, bg, line, icon('image', 30, ink, '1.2'), ink, label, ink, hint.replace('{size}', size))


def reveal(body):
    """Product and support pages: every section after the first fades up as it scrolls into view, the way apple.com product pages do.
    Only a marker is added here; site.js hides and reveals, so nothing is ever hidden without scripts or with reduced motion."""
    seen = []

    def mark(m):
        seen.append(1)
        return m.group(0) if len(seen) == 1 else '<section data-rv-group' + m.group(1)
    return re.sub(r'<section( |>)', mark, body)


def thumb(kind, tone='grey'):
    """Small neutral device tile used in summaries and lists (an icon, not a product picture)."""
    bg = '#f5f5f7' if tone == 'grey' else '#fff'
    return ('<div aria-hidden="true" style="flex: none; width: 64px; height: 64px; border-radius: 16px; background: %s; display: flex; '
            'align-items: center; justify-content: center">%s</div>') % (bg, icon(kind, 30, '#1d1d1f', '1.2'))


def faq_block(title='常见问题。', bg='#fff'):
    """Questions and answers that open one at a time. Every answer is in the page's HTML (closed ones are hidden), so
    search engines read all of them. Values: faqs [{q, a, id, open ('true'/'false'), closed, turn, toggle}]."""
    return """<section aria-labelledby="faq-h" style="background: @@BG@@; padding: 104px 0">
<div style="@@W@@">
<h2 id="faq-h" style="@@H2@@">@@TITLE@@</h2>
<div style="margin-top: 40px; max-width: 820px; border-top: 1px solid #d2d2d7">
<sc-for list="{{faqs}}" as="f" hint-placeholder-count="6">
<div style="border-bottom: 1px solid #d2d2d7">
<h3 style="margin: 0; font-size: inherit"><button type="button" aria-expanded="{{f.open}}" aria-controls="{{f.id}}" onClick="{{f.toggle}}" style="width: 100%; min-height: 76px; padding: 20px 0; background: none; border: 0; display: flex; align-items: center; justify-content: space-between; gap: 20px; text-align: left; font-size: 21px; font-weight: 600; line-height: 1.19; color: #1d1d1f">
<span>{{f.q}}</span>
<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#1d1d1f" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="flex: none; transition: transform .25s; transform: {{f.turn}}"><path d="m5 9 7 7 7-7"/></svg>
</button></h3>
<div id="{{f.id}}" hidden="{{f.closed}}"><p style="padding: 0 48px 28px 0; @@BODY@@">{{f.a}}</p></div>
</div>
</sc-for>
</div>
</div>
</section>""".replace('@@BG@@', bg).replace('@@W@@', W).replace('@@H2@@', H2).replace('@@TITLE@@', title).replace('@@BODY@@', BODY)


def faq_script(prefix):
    """The page script for faq_block: the named questions <prefix>.N.q / .a (see /*PRE:…*/), the first one open."""
    return '''class Component extends DCLogic {
  state = { open: 0 };
  renderVals() {
    /*PRE:%s*/
    const open = (this.state || {}).open;
    const faqs = L.%ss.map((f, i) => ({ q: f.q, a: f.a, id: 'faq-' + (i + 1), open: open === i ? 'true' : 'false', closed: open !== i,
                                   turn: open === i ? 'rotate(180deg)' : 'none', toggle: () => this.setState({ open: open === i ? -1 : i }) }));
    return { faqs };
  }
}
''' % (prefix, prefix)


def page(title, body, script='', props='', height=900):
    data_props = ('{%s"$preview":{"width":1440,"height":%d}}' % ((props + ',') if props else '', height))
    logic = script or 'class Component extends DCLogic {\n  renderVals() {\n    return {};\n  }\n}\n'
    return '''<!doctype html>
<html lang="%s">
<head>
<meta charset="utf-8">
<title>%s</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
%s
</style>
</helmet>
<div>

%s

</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='%s'>
%s</script>
</body>
</html>
''' % ('zh-CN', title, CSS, body, data_props, logic)


H2 = 'font-size: clamp(32px, 4.2vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08'
LEAD = 'font-size: 21px; line-height: 1.38; color: #6e6e73'
BODY = 'font-size: 17px; line-height: 1.47; color: #6e6e73'
TILE = 'background: #fff; border-radius: 28px; padding: 44px 40px; box-sizing: border-box'
INPUT = 'height: 56px; padding: 0 16px; border: 1px solid #86868b; border-radius: 12px; font-size: 17px; background: #fff; box-sizing: border-box; width: 100%'
LABEL = 'font-size: 14px; font-weight: 600'


def field(fid, label, typ='text', extra='', inner='', style='', fit=False):
    """A text field the way apple.com draws them: the label sits inside the field and moves to the top once the field has focus or a value.
    extra: more input attributes; inner: a button that sits inside the field on the right; style: layout of the wrapper;
    fit: the field never gets narrower than its label (an invisible copy of the label holds the width), so in a row with a
    button the button drops underneath in languages where the label is long, instead of the label being cut."""
    if 'placeholder=' not in extra:
        extra = (extra + ' placeholder=" "').strip()     # :placeholder-shown tells an empty field from a filled one
    sizer = ('\n<span class="ff-size" aria-hidden="true">%s</span>' % label) if fit else ''
    return '<div class="ff%s%s"%s>\n<input id="%s" type="%s" %s>\n<label for="%s">%s</label>%s%s\n</div>' % (
        ' has-btn' if inner else '', ' fit' if fit else '', (' style="%s"' % style) if style else '', fid, typ, extra, fid, label,
        ('\n' + inner) if inner else '', sizer)


def textarea(fid, label, hint, rows=3, style=''):
    return '<div class="ff"%s>\n<textarea id="%s" rows="%d" placeholder="%s"></textarea>\n<label for="%s">%s</label>\n</div>' % (
        (' style="%s"' % style) if style else '', fid, rows, hint, fid, label)


def page_head(eyebrow, title, sub=''):
    """The header every inner page opens with: optional label, page title, optional summary."""
    eyebrow_html = ('\n<p style="font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73">%s</p>' % eyebrow) if eyebrow else ''
    sub_html = ('\n<p style="margin-top: 14px; max-width: 720px; %s">%s</p>' % (LEAD, sub)) if sub else ''
    return '''<header style="@@W@@; padding-top: 64px">%s
<h1 style="margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08">%s</h1>%s
</header>'''.replace('@@W@@', W) % (eyebrow_html, title, sub_html)


def network_section(subject='机器'):
    return '''<section style="background: #f5f5f7; padding: 104px 0">
<div style="@@W@@">
<p style="font-size: 21px; font-weight: 600; line-height: 1.19; color: #6e6e73">网络</p>
<h2 data-heading-phrases style="margin-top: 8px; @@H2@@; text-wrap: balance">一台@@S@@。一条宽带。一个 IP。</h2>
<div style="margin-top: 52px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(360px, 100%), 1fr)); gap: 20px">
<div style="@@TILE@@">
@@I1@@
<h3 style="margin-top: 32px; font-size: 32px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.13">独享千兆家庭宽带。</h3>
<p style="margin-top: 12px; @@BODY@@">每台@@S@@单独接入一条金边本地的千兆家庭宽带。线路只供这一台使用，带宽不与其他用户分摊。</p>
<p style="margin-top: 26px; padding-top: 18px; border-top: 1px solid #d2d2d7; font-size: 14px; line-height: 1.43; color: #6e6e73">带宽 <span style="color: #1d1d1f; font-weight: 600">[下行 / 上行速率]</span></p>
</div>
<div style="@@TILE@@">
@@I2@@
<h3 style="margin-top: 32px; font-size: 32px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.13">独立 IP。</h3>
<p style="margin-top: 12px; @@BODY@@">每台@@S@@一个独立的 IP 地址，使用期内只归你，不与其他用户共用。</p>
<p style="margin-top: 26px; padding-top: 18px; border-top: 1px solid #d2d2d7; font-size: 14px; line-height: 1.43; color: #6e6e73">出口位置 <span style="color: #1d1d1f; font-weight: 600">柬埔寨金边</span></p>
</div>
</div>
</div>
</section>'''.replace('@@W@@', W).replace('@@H2@@', H2).replace('@@TILE@@', TILE).replace('@@BODY@@', BODY).replace('@@S@@', subject).replace('@@I1@@', icon('home', 52, width='1.1')).replace('@@I2@@', icon('globe', 52, width='1.1'))


def steps_section(title, steps, bg='#f5f5f7', card='#fff'):
    cards = ''.join('''<li style="background: %s; border-radius: 28px; padding: 40px 40px 44px">
<p style="font-size: 48px; font-weight: 600; letter-spacing: -0.02em; line-height: 1; color: #86868b">%02d</p>
<h3 style="margin-top: 26px; font-size: 24px; font-weight: 600; line-height: 1.17">%s</h3>
<p style="margin-top: 10px; %s">%s</p>
</li>
''' % (card, i + 1, t, BODY, d) for i, (t, d) in enumerate(steps))
    return '''<section style="background: %s; padding: 104px 0">
<div style="%s">
<h2 style="%s">%s</h2>
<ol style="margin-top: 52px; list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(%s, 100%%), 1fr)); gap: 20px">
%s</ol>
</div>
</section>''' % (bg, W, H2, title, '380px' if len(steps) == 4 else '260px', cards)   # four steps: two by two, never three and one


def cta_section(title, sub, primary, primary_href, secondary='咨询客服', secondary_href='Support.dc.html', bg='#fff'):
    return '''<section style="background: %s; padding: 104px 0; text-align: center">
<div style="%s">
<h2 style="%s">%s</h2>
<p style="margin-top: 14px; %s">%s</p>
<div style="margin-top: 28px; display: flex; flex-wrap: wrap; justify-content: center; gap: 14px 16px">
<a class="btn" href="%s">%s</a>
<a class="btn2" href="%s">%s</a>
</div>
</div>
</section>''' % (bg, W, H2, title, LEAD, sub, primary_href, primary, secondary_href, secondary)


def price_from(price, style='font-size: 28px; font-weight: 600; letter-spacing: -0.01em; color: #1d1d1f'):
    """Large starting price, written $79.90 in the source. The words around it are tokens, because their position differs by language (US$79.90 /月起, From $79.90/mo, ab 79,90 US$ pro Monat)."""
    return '<!--k:from_a--><span style="%s">%s</span><!--k:from_b-->' % (style, price)
