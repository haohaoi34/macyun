"""The card pages of the back office: products and their face values, card stock (imports, batches), card orders
(refunds, replacing a card, showing the codes, manual payment)."""
import math
import re

from fastapi import Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DB

from .. import cards, mailer, richtext, shoptext
from ..config import settings
from ..db import get_db
from ..models import (CARD_PRODUCT_CATEGORIES, DEFAULT_CARD_PRODUCT_CATEGORY, AuditLog, CardBatch, CardCode, CardOrder,
                      CardProduct, CardSku, User, now)
from ..security import unseal
from .views import (CST, admin, audit, back, deny, financial_review, form, payment_reference, pending_financial,
                    render, router, step_up, templates)

CARD_STATUS = {'unpaid': ('待付款', 'gray'), 'cancelled': ('已取消', 'gray'), 'preorder': ('预定中', 'orange'),
               'delivered': ('已发卡', 'green'), 'refunded': ('已退款', 'red')}
CODE_STATUS = {'available': ('可售', 'green'), 'held': ('待付款占用', 'blue'), 'sold': ('已售', 'gray'), 'void': ('已作废', 'red')}
templates.env.globals.update(CARD_STATUS=CARD_STATUS)          # the customer page (views.py) lists card orders too
_CATEGORY_LABELS = {'membership': 'Claude代开', 'gift_card': '成品号', 'other': '其他'}
templates.env.globals.update(CARD_CATEGORIES={key: _CATEGORY_LABELS[key] for key in CARD_PRODUCT_CATEGORIES},
                             DEFAULT_CARD_CATEGORY=DEFAULT_CARD_PRODUCT_CATEGORY)
METHODS = (('balance', '账户余额'), ('alipay', '支付宝'), ('usdt', 'USDT'))
PER_PAGE = 50
SLUG = re.compile(r'^[a-z0-9][a-z0-9-]{0,62}$')


def cents(text, default=None):
    """'19.9' or '$19.90' -> 1990; empty -> default."""
    t = (text or '').replace('$', '').replace(',', '').strip()
    if not t:
        return default
    try:
        v = round(float(t) * 100)
    except ValueError:
        return None
    return v if 0 <= v < 10 ** 9 else None


def whole(text, default, lo=0, hi=10 ** 6):
    try:
        v = int((text or '').strip() or default)
    except ValueError:
        return None
    return v if lo <= v <= hi else None


def _stats(db):
    t = now()
    day = t.astimezone(CST).replace(hour=0, minute=0, second=0, microsecond=0)
    month = day.replace(day=1)
    waiting = db.execute(select(func.count(), func.coalesce(func.sum(CardOrder.qty), 0)).where(CardOrder.status == 'preorder')).one()
    late = db.execute(select(func.count()).select_from(CardOrder).where(CardOrder.status == 'preorder', CardOrder.deadline_at < t)).scalar_one()
    return {'today': cards.sales(db, day), 'month': cards.sales(db, month), 'waiting': waiting[0], 'waiting_cards': int(waiting[1]), 'late': late}


# ---------- products ----------

@router.get('/cards', response_class=HTMLResponse)
def card_products(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    ps = db.execute(select(CardProduct).order_by(CardProduct.sort, CardProduct.brand, CardProduct.id)).scalars().all()
    c = cards.counts(db)
    return render(request, 'cards.html', nav='cards', tab='products', products=ps, c=c, stats=_stats(db), free=cards.free, BADGES=cards.BADGES,
                  filled=shoptext.filled, site_url=settings.site_url)


def _product_form(f, p=None):
    """Checks the product form. Returns (values, texts by language, error)."""
    v = {'slug': (f.get('slug') or '').strip().lower(), 'brand': (f.get('brand') or '').strip()[:60]}
    if not SLUG.match(v['slug']):
        return None, None, '网址标识只能用小写字母、数字和 -，例如 claude-pro'
    if v['slug'] in RESERVED:
        return None, None, '网址标识不能用 %s，它是网站自己的页面地址' % v['slug']
    if not v['brand']:
        return None, None, '请填写品牌'
    texts, err = shoptext.read_form(f)
    if err:
        return None, None, err
    v['category'] = f.get('category', p.category if p is not None else DEFAULT_CARD_PRODUCT_CATEGORY)
    if v['category'] not in CARD_PRODUCT_CATEGORIES:
        return None, None, '请选择有效的商品分类'
    lim = cents(f.get('daily_limit'), 0)
    new = cents(f.get('new_user_limit'), 0)
    if lim is None or new is None:
        return None, None, '限额请填美元金额，例如 200，不限就留空'
    v['featured'] = bool(f.get('featured'))
    v['badge'] = f.get('badge') if f.get('badge') in dict(cards.BADGES) else None
    v.update(daily_limit=lim, new_user_limit=new, sort=whole(f.get('sort'), 0, -1000, 1000) or 0,
             pay_methods=','.join(m for m, _ in METHODS if f.get('pm_' + m)) or None, active=bool(f.get('active')))
    if v['pay_methods'] and len(v['pay_methods'].split(',')) == len(METHODS):
        v['pay_methods'] = None                                   # all of them: follow the shop's settings
    return v, texts, None


# Language tabs of the product form: code, tab label, and example placeholders.
LANG_TABS = (('zh-CN', '简体中文'), ('zh-TW', '繁體中文'), ('en', 'English'), ('ja', '日本語'), ('ko', '한국어'), ('es', 'Español'),
             ('fr', 'Français'), ('de', 'Deutsch'), ('pt', 'Português'), ('ru', 'Русский'))
PH = {'zh-CN': ('Steam 钱包充值卡（美区）', '仅限美国区账户'), 'zh-TW': ('Steam 錢包儲值卡（美國區）', '僅限美國區帳號'),
      'en': ('Steam Wallet Card (US)', 'US accounts only'), 'ja': ('Steam ウォレットコード（米国）', '米国アカウント専用'),
      'ko': ('Steam 월렛 코드(미국)', '미국 계정 전용'), 'es': ('Tarjeta Steam Wallet (EE. UU.)', 'Solo cuentas de EE. UU.'),
      'fr': ('Carte Steam Wallet (États-Unis)', 'Comptes américains uniquement'), 'de': ('Steam-Guthabenkarte (USA)', 'Nur für US-Konten'),
      'pt': ('Cartão Steam Wallet (EUA)', 'Somente contas dos EUA'), 'ru': ('Карта пополнения Steam (США)', 'Только для аккаунтов США')}
RESERVED = {'buy', 'order', 'new', 'all', 'search', 'brand', 'cart', 'checkout', 'feed', 'sitemap'}


def _ctx(p=None):
    return dict(nav='cards', p=p, METHODS=METHODS, BADGES=cards.BADGES, LANGS=LANG_TABS, REQUIRED=shoptext.REQUIRED,
                PH={k: {'name': a, 'region': b} for k, (a, b) in PH.items()}, texts=shoptext.by_lang(p) if p else {},
                site_url=settings.site_url, free=cards.free)


@router.get('/cards/new', response_class=HTMLResponse)
def card_product_new(request: Request, me: User = Depends(admin)):
    return render(request, 'card_product.html', c={}, **_ctx())


@router.post('/cards/new')
async def card_product_create(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    if deny(me, 'money'):
        return back('/admin/cards/new', err=deny(me, 'money'))
    v, texts, err = _product_form(f)
    if err:
        return back('/admin/cards/new', err=err)
    if db.execute(select(CardProduct.id).where(CardProduct.slug == v['slug'])).first():
        return back('/admin/cards/new', err='网址标识 %s 已经被别的商品用了' % v['slug'])
    p = CardProduct(**v)
    shoptext.write(db, p, texts)
    db.add(p)
    db.flush()
    audit(db, request, 'card_product', 'card:%d' % p.id, '新建 %s' % p.name)
    db.commit()
    return back('/admin/cards/%d' % p.id, ok='已创建商品。接下来添加规格，再导入兑换码')


@router.post('/cards/preview', response_class=HTMLResponse)
async def card_text_preview(request: Request, me: User = Depends(admin)):
    """The back office preview of a product description: the same HTML the product page shows."""
    f = await form(request)
    return HTMLResponse(richtext.render(f.get('text') or '') or '<p class="sub">（空）</p>', headers={'Cache-Control': 'no-store'})


@router.get('/cards/{pid:int}', response_class=HTMLResponse)
def card_product_page(pid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    p = db.get(CardProduct, pid)
    if p is None:
        return back('/admin/cards', err='没有这个商品')
    return render(request, 'card_product.html', c=cards.counts(db, [s.id for s in p.skus]), **_ctx(p))


@router.post('/cards/{pid:int}')
async def card_product_save(pid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    url = '/admin/cards/%d' % pid
    p = db.get(CardProduct, pid)
    if p is None:
        return back('/admin/cards', err='没有这个商品')
    if deny(me, 'money'):
        return back(url, err=deny(me, 'money'))
    action = f.get('action')
    if action == 'product':
        v, texts, err = _product_form(f, p)
        if err:
            return back(url, err=err)
        if db.execute(select(CardProduct.id).where(CardProduct.slug == v['slug'], CardProduct.id != p.id)).first():
            return back(url, err='网址标识 %s 已经被别的商品用了' % v['slug'])
        for k, val in v.items():
            setattr(p, k, val)
        shoptext.write(db, p, texts)
        p.updated_at = now()
        audit(db, request, 'card_product', 'card:%d' % p.id, '修改 %s' % p.name)
        db.commit()
        return back(url, ok='已保存')
    if action in ('sku_add', 'sku_save'):
        s = CardSku(product_id=p.id) if action == 'sku_add' else db.get(CardSku, whole(f.get('sku_id'), 0) or 0)
        if s is None or s.product_id != p.id:
            return back(url, err='没有这个规格')
        label = (f.get('label') or '').strip()[:60]
        label_en = (f.get('label_en') or '').strip()[:60] or None
        price = cents(f.get('price'))
        max_qty, low, hours, sort = whole(f.get('max_qty'), 10, 1, 1000), whole(f.get('low_stock'), 5, 0, 100000), \
            whole(f.get('ship_hours'), 72, 1, 24 * 60), whole(f.get('sort'), 0, -1000, 1000)
        if not label or not price or None in (max_qty, low, hours, sort):
            return back(url + '#skus', err='请填写规格和售价（美元），每单最多 1–1000 份，承诺发货 1–1440 小时')
        s.label, s.label_en, s.price, s.max_qty, s.low_stock, s.ship_hours, s.sort = label, label_en, price, max_qty, low, hours, sort
        s.preorder, s.active = bool(f.get('preorder')), bool(f.get('active'))
        if action == 'sku_add':
            db.add(s)
        db.flush()
        audit(db, request, 'card_sku', 'card:%d' % p.id, '%s %s · %s' % ('添加' if action == 'sku_add' else '修改', label, '$%.2f' % (price / 100)))
        db.commit()
        return back(url + '#skus', ok='已保存规格 %s' % label)
    return back(url, err='未知操作')


# ---------- stock ----------

@router.get('/cards/stock', response_class=HTMLResponse)
def card_stock(request: Request, sku: int = 0, db: DB = Depends(get_db), me: User = Depends(admin)):
    skus = db.execute(select(CardSku).join(CardProduct).order_by(CardProduct.sort, CardProduct.brand, CardProduct.id, CardSku.sort, CardSku.price)).scalars().all()
    q = select(CardBatch).order_by(CardBatch.id.desc()).limit(100)
    if sku:
        q = q.where(CardBatch.sku_id == sku)
    batches = db.execute(q).scalars().all()
    left = dict(db.execute(select(CardCode.batch_id, func.count()).where(CardCode.batch_id.in_([b.id for b in batches] or [0]),
                                                                         CardCode.status == 'available').group_by(CardCode.batch_id)).all())
    return render(request, 'card_stock.html', nav='cards', tab='stock', skus=skus, sku=sku, batches=batches, left=left,
                  c=cards.counts(db), free=cards.free, stats=_stats(db), max_import=cards.MAX_IMPORT)


@router.post('/cards/stock')
async def card_import(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    sid = whole(f.get('sku_id'), 0) or 0
    url = '/admin/cards/stock?sku=%d' % sid
    if deny(me, 'assign'):
        return back(url, err=deny(me, 'assign'))
    s = db.get(CardSku, sid)
    if s is None:
        return back('/admin/cards/stock', err='请选择规格')
    cost = cents(f.get('cost'), 0)
    if cost is None:
        return back(url, err='进货成本请填美元金额，例如 9.2')
    try:
        batch, added, dupes, too_long, delivered = cards.import_codes(db, s, f.get('codes') or '', cost, f.get('note'), me)
    except cards.CardError:
        return back(url, err='一次最多导入 %d 张，请分几次导入' % cards.MAX_IMPORT)
    if not added:
        db.rollback()
        return back(url, err='没有新卡密：%s' % ('全部都是已经导入过的' if dupes else '请每行粘贴一张卡密'))
    audit(db, request, 'card_import', 'card:%d' % s.product_id, '%s %s · 新增 %d 张 · 重复 %d 张 · 每张成本 $%.2f · 批次 #%d' % (
        s.product.name, s.label, added, dupes, cost / 100, batch.id))
    db.commit()
    mailer.kick()
    msg = '已导入 %d 张' % added
    if dupes:
        msg += '，跳过 %d 张已经导入过的' % dupes
    if too_long:
        msg += '，跳过 %d 行超过 %d 个字符的' % (too_long, cards.MAX_CODE)
    if delivered:
        msg += '；已按付款先后给 %d 个预定订单发卡，并邮件通知了客户' % delivered
    return back(url, ok=msg)


@router.post('/cards/batches/{bid:int}/void')
async def card_batch_void(bid: int, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    b = db.get(CardBatch, bid)
    url = '/admin/cards/stock?sku=%d' % (b.sku_id if b else 0)
    if b is None:
        return back(url, err='没有这一批')
    if deny(me, 'money'):
        return back(url, err=deny(me, 'money'))
    err = step_up(request, f, me)
    if err:
        return back(url, err=err)
    reason = (f.get('reason') or '').strip()
    if not reason:
        return back(url, err='请写明作废原因')
    n = cards.void_batch(db, b, reason)
    audit(db, request, 'card_batch_void', 'card:%d' % b.sku.product_id, '批次 #%d · 作废 %d 张 · %s' % (b.id, n, reason[:200]))
    db.commit()
    return back(url, ok='已作废批次 #%d 中还没卖出的 %d 张' % (b.id, n))


# ---------- orders ----------

@router.get('/cards/orders', response_class=HTMLResponse)
def card_orders(request: Request, status: str = '', q: str = '', page: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    stmt = select(CardOrder).join(User, User.id == CardOrder.user_id)
    if status in CARD_STATUS:
        stmt = stmt.where(CardOrder.status == status)
    q = q.strip()[:80]
    if q:
        like = '%' + q.replace('%', r'\%').replace('_', r'\_') + '%'
        stmt = stmt.where(or_(CardOrder.no.ilike(like), User.email.ilike(like), CardOrder.product_name.ilike(like), CardOrder.product_name_en.ilike(like)))
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    pages = max(1, math.ceil(total / PER_PAGE))
    page = min(max(1, page), pages)
    order = (CardOrder.paid_at, CardOrder.id) if status == 'preorder' else (CardOrder.id.desc(),)
    rows = db.execute(stmt.order_by(*order).offset((page - 1) * PER_PAGE).limit(PER_PAGE)).scalars().all()
    return render(request, 'card_orders.html', nav='cards', tab='orders', rows=rows, status=status, q=q, page=page, pages=pages, total=total,
                  stats=_stats(db), CARD_STATUS=CARD_STATUS)


@router.get('/cards/orders/{no}', response_class=HTMLResponse)
def card_order(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    o = db.execute(select(CardOrder).where(CardOrder.no == no[:32])).scalar_one_or_none()
    if o is None:
        return back('/admin/cards/orders', err='没有这个点卡订单')
    return _order_page(request, db, o, None)


def _order_page(request, db, o, shown):
    c = cards.counts(db, [o.sku_id]).get(o.sku_id)
    ahead = 0
    if o.status == 'preorder':
        ahead = db.execute(select(func.coalesce(func.sum(CardOrder.qty), 0)).where(
            CardOrder.sku_id == o.sku_id, CardOrder.status == 'preorder',
            or_(CardOrder.paid_at < o.paid_at, (CardOrder.paid_at == o.paid_at) & (CardOrder.id < o.id)))).scalar_one()
    log = db.execute(select(AuditLog).where(AuditLog.target == o.no).order_by(AuditLog.id.desc()).limit(50)).scalars().all()
    codes = db.execute(select(CardCode).where(CardCode.order_id == o.id).order_by(CardCode.id)).scalars().all()
    return render(request, 'card_order.html', nav='cards', o=o, c=c or {}, ahead=int(ahead), log=log, codes=codes, shown=shown,
                  pending=pending_financial(db, [o.no]).get(o.no, []) if not deny(request.state.admin, 'money') else [],
                  CARD_STATUS=CARD_STATUS, CODE_STATUS=CODE_STATUS)


@router.post('/cards/orders/{no}', response_class=HTMLResponse)
async def card_order_action(no: str, request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    f = await form(request)
    url = '/admin/cards/orders/' + no[:32]
    o = db.execute(select(CardOrder).where(CardOrder.no == no[:32]).with_for_update()).scalar_one_or_none()
    if o is None:
        return back('/admin/cards/orders', err='没有这个点卡订单')
    action = f.get('action')
    if action == 'note':
        if deny(me, 'support'):
            return back(url, err=deny(me, 'support'))
        o.note = (f.get('note') or '').strip()[:2000] or None
        audit(db, request, 'card_note', o.no)
        db.commit()
        return back(url, ok='已保存备注')
    if deny(me, 'money'):
        return back(url, err=deny(me, 'money'))
    if action == 'cancel':
        try:
            cards.cancel(db, o)
        except cards.CardError:
            return back(url, err='只有待付款的订单可以取消')
        audit(db, request, 'card_cancel', o.no)
        db.commit()
        return back(url, ok='已取消，占用的卡密已放回库存')
    err = step_up(request, f, me)
    if err:
        return back(url, err=err)
    if action == 'reveal':
        if o.status not in ('delivered', 'refunded'):
            return back(url, err='这个订单还没有发卡')
        audit(db, request, 'card_reveal_admin', o.no, '后台查看 %d 张卡密' % o.qty)
        db.commit()
        shown = {c.id: secret for c, secret in cards.secrets_of(o)}
        for c in db.execute(select(CardCode).where(CardCode.order_id == o.id, CardCode.status == 'void')).scalars():
            shown[c.id] = unseal(c.secret)
        return _order_page(request, db, o, shown)
    if action == 'mark_paid':
        remark = (f.get('remark') or '').strip()[:128]
        if o.status not in ('unpaid', 'cancelled') or o.trade_no:
            return back(url, err='这个订单已经付过款')
        if not remark:
            return back(url, err='请填写核对依据（支付宝或链上交易号）')
        reference = payment_reference(o.pay_method, 'receipt', remark)
        if not reference and not settings.dev_mode:
            return back(url, err='请填写独立的外部交易号')
        review = financial_review(db, request, me, o.no, 'mark_paid', {'remark': remark}, reference)
        if review:
            return back(url, err=review)
        if o.status == 'cancelled':
            o.status = 'unpaid'
        cards.on_paid(db, o, remark[:64] if reference else 'MANUAL-%d' % me.id, {'manual': True, 'by': me.email, 'remark': remark})
        audit(db, request, 'card_mark_paid', o.no, remark[:300])
        db.commit()
        mailer.kick()
        return back(url, ok='已确认收款，%s' % ('已自动发卡' if o.status == 'delivered' else '没有现货，已转为预定'))
    if action == 'refund':
        if o.status not in ('preorder', 'delivered'):
            return back(url, err='只有预定中或已发卡的订单可以退款')
        to_balance = o.pay_method == 'balance' or f.get('refund_to') != 'original'
        ref = (f.get('refund_ref') or '').strip()[:120]
        remark = (f.get('remark') or '').strip()[:300]
        if not to_balance and not ref:
            return back(url, err='原路退回请填写退款交易号')
        reference = payment_reference(o.pay_method, 'refund', ref) if not to_balance else None
        if not to_balance and not reference and not settings.dev_mode:
            return back(url, err='请填写独立的外部退款交易号')
        review = financial_review(db, request, me, o.no, 'refund', {
            'amount': o.total - (o.refund_amount or 0), 'to': 'balance' if to_balance else 'original', 'ref': ref, 'remark': remark,
        }, reference)
        if review:
            return back(url, err=review)
        try:
            amount, back_n = cards.refund(db, o, me, to_balance, ref, remark)
        except cards.CardError:
            return back(url, err='只有预定中或已发卡的订单可以退款')
        audit(db, request, 'card_refund', o.no, '退 $%.2f 到%s%s · %s' % (amount / 100, '余额' if to_balance else '原支付渠道（%s）' % ref[:60],
                                                                         '，%d 张卡密放回库存' % back_n if back_n else '', (f.get('remark') or '')[:200]))
        db.commit()
        mailer.kick()
        return back(url, ok='已退款 $%.2f%s' % (amount / 100, '，客户没看过的卡密已放回库存' if back_n else ''))
    if action == 'move_email':
        from fastapi import HTTPException
        from .. import guest
        from ..api.auth import clean_email
        try:
            old, new = o.user.email, guest.move(db, o, clean_email(f.get('email')))
        except HTTPException:
            return back(url, err='邮箱格式不对')
        except guest.GuestError as e:
            return back(url, err=guest.MOVE_ERRORS.get(e.code, e.code))
        guest.notice_moved(o)
        audit(db, request, 'guest_moved', o.no, '%s → %s' % (old, new.email))
        db.commit()
        mailer.kick()
        return back(url, ok='已改成 %s%s' % (new.email, '，并给新邮箱发了付款成功的邮件' if o.status in ('preorder', 'delivered') else ''))
    if action == 'replace':
        reason = (f.get('reason') or '').strip()
        if not reason:
            return back(url, err='请写明换卡原因')
        try:
            new = cards.replace(db, o, whole(f.get('code_id'), 0) or 0, reason)
        except cards.CardError as e:
            return back(url, err={'no_stock': '这个规格没有可售的卡密了，请先补货', 'not_found': '没有这张卡'}.get(e.code, '这个订单不能换卡'))
        audit(db, request, 'card_replace', o.no, '换成第 %d 张 · %s' % (new.id, reason[:200]))
        db.commit()
        mailer.kick()
        return back(url, ok='已换卡，旧卡密已作废，并邮件通知了客户')
    return back(url, err='未知操作')
