"""Browser walk-through of balance, top-ups and API access against a running dev server (not part of pytest).
Run browser_e2e_seed.py first (admin + one Mac mini M4 in stock). Screenshots in /tmp/e2e/wallet.
Covers: top-up with simulated payment, paying an order from the balance, applying for API access, admin approval,
creating a trade key (password needed), calling the API with it, the overdue notice, the API docs page."""
import json, os, re, sys, time, urllib.request
os.environ.setdefault('DEV_MODE', '1')
sys.path.insert(0, '/home/claude/minirent/backend')
from datetime import timedelta
from sqlalchemy import select
from playwright.sync_api import sync_playwright
from app.db import SessionLocal
from app.models import Machine, OutMail, User, now
from app.security import seal

BASE = 'http://127.0.0.1:8077'
OUT = '/tmp/e2e/wallet'
os.makedirs(OUT, exist_ok=True)
errors = []
EMAIL = 'dev@example.com'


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


def api(key, method, path, body=None, headers=None):
    req = urllib.request.Request(BASE + '/api/v1' + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers=dict({'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}, **(headers or {})))
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='en-US')
    page = ctx.new_page()
    page.on('dialog', lambda dialog: dialog.accept())
    page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    page.on('console', lambda m: m.type == 'error' and '401' not in m.text and errors.append('console: %s' % m.text))
    h = {'X-MB': '1'}
    ctx.request.post(BASE + '/api/auth/code', data={'email': EMAIL, 'purpose': 'register', 'lang': 'en'}, headers=h)
    terms_version = ctx.request.get(BASE + '/api/config', headers=h).json()['terms_version']
    r = ctx.request.post(BASE + '/api/auth/register', data={
        'email': EMAIL, 'code': code_for(EMAIL), 'password': 'goodpass123', 'lang': 'en',
        'terms_accepted': True, 'terms_version': terms_version,
    }, headers=h)
    assert r.ok, r.text()

    # 1. Balance tab: top up $200 (simulated payment in development)
    page.goto(BASE + '/en/account/?tab=balance')
    page.get_by_text('Add funds.').first.wait_for()
    page.get_by_role('button', name='$200', exact=True).click()
    page.get_by_role('button', name=re.compile('^Crypto')).first.click()
    shot(page, '01_balance_empty_en')
    page.get_by_role('button', name='Pay $200').click()
    page.get_by_role('button', name='Simulate payment (development)').click()
    page.get_by_text('Your top-up has arrived').first.wait_for()
    page.get_by_text('$200', exact=True).first.wait_for()
    shot(page, '02_balance_topped_up_en')

    # 2. Order a Mac mini paid from the balance
    page.goto(BASE + '/en/configure/mac-mini/')
    page.get_by_role('button', name=re.compile('^M4')).first.click()
    page.get_by_role('button', name=re.compile('^Account balance')).first.click()
    page.get_by_text('$99.90 from your account balance').first.wait_for()
    page.locator('#agree').check()
    shot(page, '03_order_with_balance_en', full=False)
    page.get_by_role('button', name='Place order and pay').click()
    page.wait_for_url(re.compile(r'/en/orders/\?no=MB'))
    page.get_by_text('Your Mac is ready.').first.wait_for()
    page.get_by_text('From your account balance').first.wait_for()
    shot(page, '04_order_paid_from_balance_en')
    page.goto(BASE + '/en/account/?tab=balance')
    page.get_by_text('$100.10', exact=True).first.wait_for()
    assert 'Order MB' in page.inner_text('body')

    # 3. Apply for API access
    page.goto(BASE + '/en/account/?tab=api')
    page.get_by_text('Apply for API access.').first.wait_for()
    page.locator('#a-company').fill('Acme Mobile')
    page.locator('#a-use').fill('short')
    page.get_by_role('button', name='Submit application').click()
    page.get_by_text('at least 20 characters').first.wait_for()
    page.locator('#a-use').fill('Our CI starts three Mac minis every night to build and sign our iOS apps.')
    page.get_by_role('button', name='6–20 machines').click()
    shot(page, '05_api_apply_en')
    page.get_by_role('button', name='Submit application').click()
    page.get_by_text('Application received.').first.wait_for()
    shot(page, '06_api_pending_en', full=False)

    # 4. Admin approves (separate browser context so the customer stays signed in)
    actx = b.new_context(viewport={'width': 1360, 'height': 900}, locale='zh-CN')
    ap = actx.new_page()
    ap.goto(BASE + '/admin/login')
    ap.locator('input[name=email]').fill('boss@minibay.test')
    ap.locator('input[name=password]').fill('adminpass1')
    ap.get_by_role('button', name=re.compile('登录')).click()
    ap.goto(BASE + '/admin/api')
    ap.get_by_text('Our CI starts three Mac minis').first.wait_for()
    shot(ap, '07_admin_api_review_zh')
    ap.get_by_role('button', name='批准').click()
    ap.get_by_text('已批准，并已发邮件通知客户').first.wait_for()

    # 5. Customer creates a read key and a trade key
    page.goto(BASE + '/en/account/?tab=api')
    page.get_by_text('Create key').first.wait_for()
    page.locator('#k-name').fill('Dashboard (read)')
    page.get_by_role('button', name='Create key').click()
    page.get_by_text('Your new key is ready.').first.wait_for()
    read_key = page.locator('text=/^mcy_live_[A-Za-z0-9]{40}$/').first.inner_text()
    page.get_by_role('button', name='I’ve saved it').click()
    page.locator('#k-name').fill('CI build server')
    page.get_by_role('button', name=re.compile('^Trade')).first.click()
    page.locator('#k-ips').fill('127.0.0.1')
    before = len(errors)                     # the two refusals below (no password, then a wrong one) are meant to fail with 400
    page.get_by_role('button', name='Create key').click()
    page.get_by_text('Current password').first.wait_for()
    page.get_by_role('button', name='Create key').click()
    page.get_by_text('Your current password is incorrect.').first.wait_for()
    errors[before:] = [e for e in errors[before:] if '400 (Bad Request)' not in e]
    page.locator('#k-pw').fill('goodpass123')
    page.get_by_role('button', name='Create key').click()
    page.get_by_text('Your new key is ready.').first.wait_for()
    trade_key = page.locator('text=/^mcy_live_[A-Za-z0-9]{40}$/').first.inner_text()
    shot(page, '08_api_new_key_en')
    page.get_by_role('button', name='I’ve saved it').click()
    page.get_by_text('IP allowlist: 127.0.0.1/32').first.wait_for()
    shot(page, '09_api_keys_en')

    # 6. The keys at work
    st, acc = api(read_key, 'GET', '/account')
    assert st == 200 and acc['balance'] == 10010, acc
    st, j = api(read_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb'}, {'Idempotency-Key': 'read-1'})
    assert st == 403 and j['error'] == 'insufficient_scope', j
    st, j = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb'})
    assert st == 400 and j['error'] == 'missing_idempotency_key', j   # retries must be safe: the key is required
    st, j = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb', 'monts': 1}, {'Idempotency-Key': 'typo-1'})
    assert st == 400 and j['fields'][0]['field'] == 'monts', j          # a misspelt field is an error, not ignored
    st, j = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb'}, {'Idempotency-Key': 'nightly-0'})
    assert st == 409 and j['error'] == 'out_of_stock', j                 # the only M4 is rented: nothing charged
    db = SessionLocal()
    db.add(Machine(label='TPE-A02', model='Mac mini', chip='M4', cpu=10, gpu=10, memory_gb=16, storage_gb=256, ip='203.0.113.25',
                   ssh_user='admin', ssh_password=seal('Mb-9xQ'), status='available'))
    db.commit()
    st, j = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb'}, {'Idempotency-Key': 'nightly-1'})
    assert st == 201 and j['order']['status'] == 'delivered' and j['account']['balance'] == 20, j     # $100.10 - $99.90
    assert j['device']['connection']['ssh_password'] == 'Mb-9xQ'
    db.add(Machine(label='TPE-A03', model='Mac mini', chip='M4', cpu=10, gpu=10, memory_gb=16, storage_gb=256, ip='203.0.113.26',
                   ssh_user='admin', ssh_password=seal('Mb-7pR'), status='available'))
    db.commit()
    db.close()
    st, j = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb', 'months': 3}, {'Idempotency-Key': 'nightly-1b'})
    assert st == 402 and j['error'] == 'insufficient_funds', j            # 20 cents left

    # 7. Credit line: the admin grants $500, the API starts a machine on credit, the debt goes past due
    db = SessionLocal()
    u = db.execute(select(User).where(User.email == EMAIL)).scalar_one()
    u.credit_limit = 50000
    db.commit()
    db.close()
    st, j = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb', 'months': 3}, {'Idempotency-Key': 'nightly-2'})
    assert st == 201 and j['order']['status'] == 'delivered' and j['account']['balance'] < 0, j
    st2, j2 = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb', 'months': 3}, {'Idempotency-Key': 'nightly-2'})
    assert st2 == 200 and j2['order']['no'] == j['order']['no']
    page.goto(BASE + '/en/account/?tab=balance')
    page.get_by_text('Credit line').first.wait_for()
    shot(page, '10_balance_on_credit_en')
    db = SessionLocal()
    u = db.execute(select(User).where(User.email == EMAIL)).scalar_one()
    u.debt_since = now() - timedelta(days=10)
    u.lang = 'zh-CN'
    db.commit()
    db.close()
    zctx = b.new_context(viewport={'width': 1280, 'height': 900}, locale='zh-CN', storage_state=ctx.storage_state())
    zp = zctx.new_page()
    zp.goto(BASE + '/zh-cn/account/?tab=balance')
    zp.get_by_text('已超过补款期限').first.wait_for()
    shot(zp, '11_balance_overdue_zh')
    st, j = api(trade_key, 'POST', '/orders', {'sku': 'mac-mini_m4_10c10g_16gb_256gb'}, {'Idempotency-Key': 'nightly-3'})
    assert st == 402 and j['error'] == 'account_overdue', j

    # 8. Admin: user page with balance, credit, ledger and keys; Telegram page; billing overview
    ap.goto(BASE + '/admin/users/%d' % u.id)
    ap.get_by_text('余额与欠费额度').first.wait_for()
    shot(ap, '12_admin_user_wallet_zh')
    ap.goto(BASE + '/admin/billing')
    shot(ap, '13_admin_billing_zh')
    ap.goto(BASE + '/admin/notify')
    shot(ap, '14_admin_telegram_zh')
    ap.goto(BASE + '/admin/settings')
    shot(ap, '15_admin_settings_zh')

    # 9. API docs in three languages, desktop and phone
    for lang in ('en', 'ja', 'ru'):
        page.goto(BASE + '/%s/developers/' % lang)
        page.wait_for_timeout(300)
        shot(page, '16_docs_%s' % lang)
    mctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, locale='zh-CN')
    mp = mctx.new_page()
    mp.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    mp.goto(BASE + '/zh-cn/developers/')
    shot(mp, '17_docs_zh_phone')
    b.close()

print('ERRORS:', errors)
print('done')
