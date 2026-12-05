"""Opening a payment for an order or a top-up, and settling the gateways' callbacks.

  alipay  through the 易支付 (EPay) gateway, charged in CNY at the back-office exchange rate
  usdt    through epusdt, charged in US dollars' worth of USDT (or another stablecoin the gateway offers)

Orders are numbered MB…, top-ups TU…, card orders CD…. A callback is trusted only when its signature is valid, its merchant id,
amount and order match, and (for USDT) the gateway confirms the trade as paid when asked directly. Repeated
callbacks are harmless: the first one pays, the rest are acknowledged."""
import logging
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from . import billing, cards, epay, epusdt, fulfill, mailer, notify, store
from .config import settings
from .models import AuditLog, CardOrder, Order, TopUp, now

log = logging.getLogger('macyun.payments')


def _cents(x):
    return x.amount if isinstance(x, TopUp) else x.total


def _cny(x):
    return x.amount_cny if isinstance(x, TopUp) else x.total_cny


def _lock(db: DB, x):
    """The same order or top-up, locked and read afresh."""
    cls = type(x)
    return db.execute(select(cls).where(cls.id == x.id).with_for_update().execution_options(populate_existing=True)).scalar_one()


def link(db: DB, x):
    """The checkout address for an unpaid order or top-up; None in development without a gateway (the page then
    offers a simulated payment). For USDT this commits the current transaction first, so no database lock is held
    while the gateway answers."""
    lang = mailer.site_dir(mailer.lang_of(x.lang))
    if x.pay_method == 'alipay':
        if not store.epay_ready(db):
            if settings.dev_mode:
                return None
            raise HTTPException(503, 'pay_unavailable')
        return epay.pay_url(store.get(db, 'epay_gateway'), store.get(db, 'epay_pid'), store.get(db, 'epay_key'), method='alipay',
                            out_trade_no=x.no, name='macyun %s' % x.no, money_fen=_cny(x), notify_url=settings.site_url + '/api/pay/notify',
                            return_url=settings.site_url + '/api/pay/return?l=' + lang, sitename=store.get(db, 'site_name'))
    if x.pay_method == 'usdt':
        if not store.epusdt_ready(db):
            if settings.dev_mode:
                return None
            raise HTTPException(503, 'pay_unavailable')
        x = _lock(db, x)
        if _is_paid(x) or x.status == 'cancelled':
            raise HTTPException(409, 'not_unpaid')
        if x.pay_url and x.pay_expires and x.pay_expires > now() + timedelta(minutes=2):
            return x.pay_url                         # the checkout that is still open
        x.pay_attempt = (x.pay_attempt or 0) + 1     # a fresh checkout needs a fresh gateway order id
        oid = x.no if x.pay_attempt == 1 else '%s-%d' % (x.no, x.pay_attempt)
        base, pid, key = store.get(db, 'epusdt_base'), store.get(db, 'epusdt_pid'), store.get(db, 'epusdt_key')
        token, network = store.get(db, 'epusdt_token'), store.get(db, 'epusdt_network')
        db.commit()                                  # release the row lock before waiting for the gateway
        try:
            r = epusdt.create(base, pid, key, oid, _cents(x), notify_url=settings.site_url + '/api/pay/usdt/notify',
                              redirect_url='%s/api/pay/usdt/return?no=%s&l=%s' % (settings.site_url, x.no, lang),
                              name='macyun %s' % x.no, token=token, network=network)
        except epusdt.GatewayError as e:
            log.warning('usdt checkout for %s failed: %s', x.no, e)
            x = _lock(db, x)
            if not x.pay_ref and x.status == 'unpaid':
                x.status = 'cancelled'               # it never got a checkout: no half-made order is left waiting
            db.commit()
            raise HTTPException(503, 'pay_unavailable')
        x = _lock(db, x)
        x.pay_ref = r['trade_id'][:64]
        x.pay_refs = ','.join(filter(None, [x.pay_refs, x.pay_ref]))[-4000:]   # any of these may still be paid
        x.pay_url = r['payment_url']
        try:
            x.pay_expires = datetime.fromtimestamp(int(r['expiration_time']), tz=timezone.utc)
        except (TypeError, ValueError, OverflowError):
            x.pay_expires = now() + timedelta(minutes=20)
        return x.pay_url
    raise HTTPException(400, 'bad_pay_method')


def _find(db: DB, no, lock=True):
    """The order, card order or top-up with this number (locked, unless lock=False)."""
    cls = {'TU': TopUp, 'MB': Order, 'CD': CardOrder}.get(no[:2])
    if cls is None:
        return None
    q = select(cls).where(cls.no == no).execution_options(populate_existing=True)
    return db.execute(q.with_for_update() if lock else q).scalar_one_or_none()


def _is_paid(x):
    return x.status == 'paid' if isinstance(x, TopUp) else x.status not in ('unpaid', 'cancelled')


def _pay(db: DB, x, trade_no, raw):
    if isinstance(x, TopUp):
        billing.credit_topup(db, x, trade_no, raw)
        return
    if x.status == 'cancelled' and not x.trade_no:
        x.status = 'unpaid'                      # paid after the unpaid window closed: honour it
        db.add(AuditLog(action='late_payment', target=x.no))
    if isinstance(x, CardOrder):
        cards.on_paid(db, x, trade_no, raw)     # its held cards went back when it was cancelled: it waits as a pre-order
        return
    fulfill.on_paid(db, x, trade_no, raw)


def settle_usdt(db: DB, raw: bytes):
    """An epusdt callback. Returns True to acknowledge it ('ok'), False to have the gateway retry later.
    Paid only when: the signature is right, the trade is one we opened for this order, the amount matches, and the
    gateway itself confirms the trade as paid when asked directly. No lock is held while asking."""
    if len(raw) > 20000:
        return False
    try:
        data = epusdt.parse_notify(raw)
    except ValueError:
        return False
    if not epusdt.verify(data, store.get(db, 'epusdt_key')):
        log.warning('usdt notify: bad signature for %s', str(data.get('order_id'))[:40])
        notify.security_once('usdt-sig', '<b>收到签名错误的 USDT 回调</b>\n订单号：%s\n可能有人在伪造付款通知，已拒绝。' % notify.e(str(data.get('order_id'))[:40]))
        return False
    if data.get('pid') != store.get(db, 'epusdt_pid') or data.get('status') != '2':
        return False
    oid, trade = str(data.get('order_id') or ''), str(data.get('trade_id') or '')
    no = oid.split('-', 1)[0]
    x = _find(db, no, lock=False) if no.isalnum() else None
    if x is None or x.pay_method != 'usdt':
        db.add(AuditLog(action='pay_unknown', target=oid[:64], detail='usdt trade %s' % trade[:64]))
        db.commit()
        return True                              # nothing of ours: stop the retries
    if _is_paid(x):
        return True
    if trade not in (x.pay_refs or x.pay_ref or '').split(','):
        db.add(AuditLog(action='pay_mismatch', target=x.no, detail='usdt trade %s was not opened for this order' % trade[:64]))
        notify.alert(db, '<b>USDT 回调的交易号不属于这个订单</b>\n%s 收到交易号 %s 的回调，但这个交易号不是为它创建的，未入账，请人工核对。' % (
            x.no, notify.e(trade[:64])))
        db.commit()
        return True
    if not epusdt.same_amount(data.get('amount'), _cents(x)):
        db.add(AuditLog(action='pay_mismatch', target=x.no, detail='usdt paid %s USD, due %d cents' % (str(data.get('amount'))[:20], _cents(x))))
        notify.alert(db, '<b>USDT 付款金额不符</b>\n%s 应付 $%d.%02d，回调金额 %s USD，未入账，请人工核对。' % (
            x.no, *divmod(_cents(x), 100), notify.e(str(data.get('amount'))[:20])))
        db.commit()
        return True
    base = store.get(db, 'epusdt_base')
    db.commit()                                  # nothing is locked while the gateway answers
    confirmed = epusdt.paid_status(base, trade)
    if not confirmed:                            # unreachable, or the gateway does not (yet) call it paid: try again later
        log.warning('usdt notify for %s: gateway has not confirmed trade %s', x.no, trade)
        return False
    x = _find(db, no)
    if not _is_paid(x):
        _pay(db, x, trade[:64], {k: str(v)[:200] for k, v in data.items() if k != 'signature'})
    db.commit()
    mailer.kick()
    return True


def settle_epay(db: DB, params: dict):
    """An EPay (Alipay) callback or return. Returns (ok, order_or_topup).
    Paid only when: the signature is right, merchant, order and amount match, and (unless switched off in the back
    office) the gateway's own order lookup also says it is paid. No lock is held while asking."""
    key = store.get(db, 'epay_key')
    if not key or not epay.verify(params, key):
        log.warning('epay: bad signature for %s', str(params.get('out_trade_no'))[:40])
        if params.get('sign'):
            notify.security_once('epay-sig', '<b>收到签名错误的支付宝回调</b>\n订单号：%s\n可能有人在伪造付款通知，已拒绝。' % notify.e(str(params.get('out_trade_no'))[:40]))
        return False, None
    if str(params.get('pid')) != store.get(db, 'epay_pid') or params.get('trade_status') != 'TRADE_SUCCESS':
        return False, None
    no = str(params.get('out_trade_no') or '')
    x = _find(db, no, lock=False) if no.isalnum() else None
    if x is None or x.pay_method != 'alipay':
        return False, None
    try:
        paid = epay.fen(params.get('money'))
    except ValueError:
        return False, x
    if paid != _cny(x):
        db.add(AuditLog(action='pay_mismatch', target=x.no, detail='paid %s, due %d fen' % (params.get('money'), _cny(x))))
        notify.alert(db, '<b>支付宝付款金额不符</b>\n%s 应付 ¥%d.%02d，回调金额 %s，未入账，请人工核对。' % (
            x.no, *divmod(_cny(x), 100), notify.e(str(params.get('money'))[:20])))
        db.commit()
        return False, x
    if _is_paid(x):
        return True, x
    if store.get(db, 'epay_verify') == '1':
        gateway, pid = store.get(db, 'epay_gateway'), store.get(db, 'epay_pid')
        db.commit()                              # nothing is locked while the gateway answers
        q = epay.query(gateway, pid, key, no)
        try:
            ok = (q is not None and str(q.get('status')) == '1' and str(q.get('out_trade_no')) == no
                  and epay.fen(q.get('money')) == paid
                  and (not q.get('trade_no') or not params.get('trade_no') or str(q.get('trade_no')) == str(params.get('trade_no'))))
        except ValueError:
            ok = False
        if not ok:
            log.warning('epay notify for %s: the gateway lookup does not confirm it (%s)', no, 'unreachable' if q is None else q.get('status'))
            return False, x                      # the gateway sends the notification again later
    x = _find(db, no)
    if not _is_paid(x):
        _pay(db, x, str(params.get('trade_no') or '')[:64], {k: str(v)[:200] for k, v in params.items()})
    db.commit()
    mailer.kick()
    return True, x
