"""Browser walk-through of the live site against a running dev server (not part of pytest).
   1. DEV_MODE=1 uvicorn app.main:app --port 8077      (serves ../dist and the API)
   2. DEV_MODE=1 python3 tests/browser_e2e_seed.py      (admin, one Mac mini M4 in stock, code WELCOME10)
   3. DEV_MODE=1 python3 tests/browser_e2e.py           (screenshots in /tmp/e2e/shots)
Covers: stock badge, AI + ban protection, discount code, sign-up with email code and return to the saved configuration,
order, simulated payment, automatic delivery with SSH / UU 远程 / 向日葵 details, pre-order, admin restock -> delivery."""
import os, re, sys, time
os.environ.setdefault('DEV_MODE', '1')
sys.path.insert(0, '/home/claude/minirent/backend')
from sqlalchemy import select
from playwright.sync_api import sync_playwright
from app.db import SessionLocal
from app.models import OutMail

BASE = 'http://127.0.0.1:8077'
OUT = '/tmp/e2e/shots'
os.makedirs(OUT, exist_ok=True)
errors = []

def code_for(email):
    for _ in range(30):
        db = SessionLocal()
        m = db.execute(select(OutMail).where(OutMail.to == email, OutMail.kind == 'code').order_by(OutMail.id.desc())).scalars().first()
        db.close()
        if m:
            return re.search(r'(?<!\d)(\d{6})(?!\d)', m.body).group(1)
        time.sleep(0.3)
    raise SystemExit('no code mail')

def shot(page, name, full=True):
    page.screenshot(path='%s/%s.png' % (OUT, name), full_page=full)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.new_page()
    page.on('dialog', lambda dialog: dialog.accept())
    page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    page.on('console', lambda m: m.type == 'error' and '401' not in m.text and errors.append('console: %s' % m.text))

    # 1. configurator: stock badge, AI + ban protection, discount code
    page.goto(BASE + '/zh-cn/configure/mac-mini/')
    page.get_by_text('预定 · 72 小时内开通').first.wait_for()   # the default M6 is not in stock
    page.get_by_role('button', name=re.compile('^M4')).first.click()
    page.get_by_text('现货 · 付款后自动开通').first.wait_for()
    page.get_by_role('button', name=re.compile('^Max')).first.click()            # Claude Max, US$100 tier
    page.get_by_role('button', name=re.compile('^封号包赔')).first.click()
    page.locator('#promo').fill('welcome10')
    page.get_by_role('button', name='使用', exact=True).click()
    page.get_by_text('已使用折扣码 WELCOME10').first.wait_for()
    txt = page.inner_text('body')
    assert '折扣码 WELCOME10' in txt, 'discount row'
    page.get_by_role('button', name='提交订单并付款').click()
    page.get_by_text('请先勾选同意服务条款、退款规则和隐私政策。').first.wait_for()
    page.locator('#agree').check()
    page.locator('#im').fill('wx_test_01')
    shot(page, '01_configure_zh')
    page.get_by_role('button', name='提交订单并付款').click()
    page.wait_for_url(re.compile(r'/zh-cn/login/\?next='))

    # 2. register from the login page, come back to the saved configuration
    nxt = page.url.split('next=')[1]
    page.goto(BASE + '/zh-cn/register/?next=' + nxt)
    page.locator('#reg-email').fill('buyer@example.com')
    page.get_by_role('button', name='获取验证码').click()
    page.get_by_text('验证码已发送到 buyer@example.com').first.wait_for()
    page.locator('#reg-code').fill(code_for('buyer@example.com'))
    page.locator('#reg-pw').fill('goodpass123')
    page.locator('#reg-pw2').fill('goodpass123')
    page.locator('#reg-agree').check()
    shot(page, '02_register_zh', full=False)
    page.get_by_role('button', name='注册').click()
    page.wait_for_url(re.compile(r'/zh-cn/configure/mac-mini/'))
    page.get_by_text('已使用折扣码 WELCOME10').first.wait_for()
    assert page.locator('#im').input_value() == 'wx_test_01'
    assert 'buyer@example.com' in page.inner_text('body')
    page.get_by_role('button', name='提交订单并付款').click()
    page.wait_for_url(re.compile(r'/zh-cn/orders/\?no=MB'))
    page.get_by_text('等待付款').first.wait_for()
    shot(page, '03_order_unpaid_zh')
    page.get_by_role('button', name='模拟付款（开发模式）').click()
    page.get_by_text('你的 Mac 已经开通').first.wait_for()
    shot(page, '04_order_delivered_zh')

    # 3. my devices: remote access details
    page.get_by_role('link', name='查看我的设备').click()
    page.get_by_text('UU 远程 设备代码').first.wait_for()
    body = page.inner_text('body')
    for s in ['832 541 907', '1 284 556 790', 'ssh admin@203.0.113.24', '开通中']:
        assert s in body, s
    assert 'Mb-8f3K-2q' not in body
    page.get_by_role('button', name='显示').first.click()
    assert 'Mb-8f3K-2q' in page.inner_text('body')
    shot(page, '05_account_zh')

    # 4. pre-order: Mac Studio is not in stock
    page.goto(BASE + '/zh-cn/configure/mac-studio/')
    page.get_by_text('预定 · 72 小时内开通').first.wait_for()
    page.locator('#agree').check()
    page.get_by_role('button', name='提交订单并付款').click()
    page.wait_for_url(re.compile(r'/orders/\?no='))
    page.get_by_role('button', name='模拟付款（开发模式）').click()
    page.get_by_text('付款成功，已为你预定').first.wait_for()
    shot(page, '06_order_preorder_zh')
    page.goto(BASE + '/zh-cn/account/')
    page.get_by_text('预定中').first.wait_for()
    shot(page, '07_account_preorder_zh')

    # 5. English account and order pages, same session
    page.goto(BASE + '/en/account/')
    page.get_by_text('UU Remote device code').first.wait_for()
    shot(page, '08_account_en')
    page.get_by_role('button', name='Order History').click()
    shot(page, '09_orders_en', full=False)

    # 6. admin: add a Mac Studio -> the pre-order is delivered automatically
    actx = b.new_context(viewport={'width': 1280, 'height': 900}); adm = actx.new_page()
    adm.on('pageerror', lambda e: errors.append('admin pageerror: %s' % e))
    adm.goto(BASE + '/admin/login')
    adm.fill('#email', 'boss@minibay.test'); adm.fill('#password', 'adminpass1'); adm.click('button[type=submit]')
    adm.wait_for_url(BASE + '/admin/')
    shot(adm, '10_admin_dashboard')
    link = adm.get_by_role('link', name='添加机器').first
    link.click()
    adm.fill('#label', 'TPE-S01'); adm.fill('#ip', '203.0.113.31'); adm.fill('#ssh_user', 'admin'); adm.fill('#ssh_password', 'St-91xQ')
    adm.fill('#uu_code', '771 230 554'); adm.fill('#uu_password', 'uu-Q2m8'); adm.fill('#sunlogin_id', '2 993 104 615'); adm.fill('#sunlogin_code', 'p3n8ra')
    adm.get_by_role('button', name='保存', exact=True).click()
    adm.get_by_text('自动开通了 1 个预定订单').first.wait_for()
    shot(adm, '11_admin_machine_saved')
    adm.goto(BASE + '/admin/users')
    shot(adm, '12_admin_users')
    adm.get_by_role('link', name='buyer@example.com').click()
    shot(adm, '13_admin_user')
    adm.goto(BASE + '/admin/devices?status=ai')
    shot(adm, '14_admin_ai_todo')

    page.goto(BASE + '/zh-cn/account/')
    page.get_by_text('771 230 554').first.wait_for()
    shot(page, '15_account_after_restock_zh')
    b.close()

print('ERRORS:', errors)
print('done')
