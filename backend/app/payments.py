"""Checkout intents and the settlement inbox for EPay and epusdt."""
import hashlib
import json
import logging
import re
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DB

from . import billing, cards, epay, epusdt, fulfill, mailer, notify, store
from .config import settings
from .models import AuditLog, BrowserCheckout, CardOrder, FinancialApproval, Order, PaymentAttempt, PaymentReceipt, TopUp, now

log = logging.getLogger('macyun.payments')
INTENT_KEY = re.compile(r'[A-Za-z0-9._:\-]{1,64}')
ORDER_NUMBER = re.compile(r'(?:MB|TU|CD)[0-9]{14}')
MERCHANT_ORDER = re.compile(r'(?:MB|TU|CD)[0-9]{14}(?:-[0-9]{1,8})?')
TRADE_NUMBER = re.compile(r'[A-Za-z0-9._:\-]{1,128}')
PAYMENT_FIELDS = {'pid', 'out_trade_no', 'order_id', 'trade_no', 'trade_id', 'status', 'trade_status', 'money', 'amount',
                  'actual_amount', 'receive_address', 'block_transaction_id', 'token', 'network', 'currency', 'type'}


class CheckoutAmount(BaseModel):
    max_total: int | None = Field(default=None, ge=0, strict=True)
    expected_total_cny: int | None = Field(default=None, ge=0, strict=True)


def check_amount(total, total_cny, max_total=None, expected_total_cny=None):
    if (max_total is not None and total > max_total) or (expected_total_cny is not None and total_cny != expected_total_cny):
        raise HTTPException(409, 'price_changed')


def browser_intent(db, user, key, body, kind, resource=None):
    key = (key or '').strip()
    if key and not INTENT_KEY.fullmatch(key):
        raise HTTPException(400, 'bad_idempotency_key')
    if not key and not settings.dev_mode:
        raise HTTPException(400, 'missing_idempotency_key')
    if not settings.dev_mode and (body.max_total is None or (body.pay_method == 'alipay' and body.expected_total_cny is None)):
        raise HTTPException(400, 'missing_checkout_amount')
    payload = json.dumps([kind, resource, body.model_dump(mode='json')], sort_keys=True, separators=(',', ':'))
    fingerprint = hashlib.sha256(payload.encode()).hexdigest()
    user = billing.lock(db, user.id)
    if user.status != 'active':
        raise HTTPException(401, 'login_required')
    old = db.get(BrowserCheckout, (user.id, key)) if key else None
    if old and old.request_hash != fingerprint:
        raise HTTPException(409, 'idempotency_conflict')
    return user, key, fingerprint, old.local_no if old else None


def record_intent(db, user, key, fingerprint, local_no):
    if key:
        db.add(BrowserCheckout(user_id=user.id, key=key, request_hash=fingerprint, local_no=local_no))


def _cents(x):
    return x.amount if isinstance(x, TopUp) else x.total


def _cny(x):
    return x.amount_cny if isinstance(x, TopUp) else x.total_cny


def _transaction(db, no, lock=False):
    cls = {'MB': Order, 'TU': TopUp, 'CD': CardOrder}.get(no[:2])
    if cls is None:
        return None
    q = select(cls).where(cls.no == no).execution_options(populate_existing=True)
    return db.execute(q.with_for_update() if lock else q).scalar_one_or_none()


def _checkout_unavailable():
    return HTTPException(503, 'pay_unavailable', headers={'Retry-After': '10'})


def _attempt(db, provider, merchant, merchant_order):
    return db.execute(select(PaymentAttempt).filter_by(provider=provider, merchant=merchant, merchant_order=merchant_order)
                      .execution_options(populate_existing=True)).scalar_one_or_none()


def link(db: DB, x):
    """Persist a merchant attempt before making its checkout usable."""
    x = _transaction(db, x.no, lock=True)
    if x.status != 'unpaid':
        if x.status == 'cancelled':
            raise HTTPException(409, 'not_unpaid')
        return None
    lang = mailer.site_dir(mailer.lang_of(x.lang))
    if x.pay_method == 'alipay':
        return _epay_link(db, x, lang)
    if x.pay_method == 'usdt':
        return _usdt_link(db, x, lang)
    raise HTTPException(400, 'bad_pay_method')


def _epay_link(db, x, lang):
    if not store.epay_ready(db):
        if settings.dev_mode:
            return None
        raise _checkout_unavailable()
    gateway, merchant, key = _provider(db, 'alipay')
    prior = db.execute(select(PaymentAttempt).filter_by(local_no=x.no, provider='alipay')).scalar_one_or_none()
    if prior and (prior.merchant != merchant or prior.gateway != gateway):
        raise _checkout_unavailable()
    if not prior:
        db.add(PaymentAttempt(local_no=x.no, provider='alipay', merchant=merchant, merchant_order=x.no, gateway=gateway,
                              currency='CNY', amount=_cny(x), state='open'))
    return epay.pay_url(gateway, merchant, key, method='alipay', out_trade_no=x.no, name='macyun %s' % x.no,
                        money_fen=_cny(x), notify_url=settings.site_url + '/api/pay/notify',
                        return_url=settings.site_url + '/api/pay/return?l=' + lang, sitename=store.get(db, 'site_name'))


def _usdt_link(db, x, lang):
    if not store.epusdt_ready(db):
        if settings.dev_mode:
            return None
        raise _checkout_unavailable()
    if x.pay_url and x.pay_expires and x.pay_expires > now():
        return x.pay_url
    prior = db.execute(select(PaymentAttempt).filter_by(local_no=x.no, provider='usdt')
                       .order_by(PaymentAttempt.id.desc()).limit(1)).scalar_one_or_none()
    if prior and prior.state in ('opening', 'unknown'):
        raise _checkout_unavailable()
    gateway, merchant, key = _provider(db, 'usdt')
    token, network = store.get(db, 'epusdt_token'), store.get(db, 'epusdt_network')
    x.pay_attempt = (x.pay_attempt or 0) + 1
    no = x.no
    oid = no if x.pay_attempt == 1 else '%s-%d' % (no, x.pay_attempt)
    attempt = PaymentAttempt(local_no=no, provider='usdt', merchant=merchant, merchant_order=oid, gateway=gateway, currency='USD',
                             amount=_cents(x), token=token or None, network=network or None, state='opening')
    db.add(attempt)
    db.commit()                                     # an early callback can now identify this attempt
    try:
        result = epusdt.create(gateway, merchant, key, oid, attempt.amount,
                               notify_url=settings.site_url + '/api/pay/usdt/notify',
                               redirect_url='%s/api/pay/usdt/return?no=%s&l=%s' % (settings.site_url, no, lang),
                               name='macyun %s' % no, token=token, network=network)
        trade = result['trade_id']
        if not TRADE_NUMBER.fullmatch(trade):
            raise epusdt.GatewayError('invalid transaction identifier')
    except epusdt.GatewayError:
        x = _transaction(db, no, lock=True)
        db.refresh(attempt)
        if x.paid_at:
            return None
        attempt.state = 'unknown'
        db.commit()
        log.warning('USDT checkout outcome requires verification for %s', oid)
        notify.security_once('usdt:checkout', '<b>USDT 收银台创建结果待核对</b>\n订单：%s' % notify.e(oid))
        raise _checkout_unavailable() from None
    x = _transaction(db, no, lock=True)
    db.refresh(attempt)
    if attempt.trade_no and attempt.trade_no != trade:
        attempt.state = 'unknown'
        db.commit()
        raise _checkout_unavailable()
    attempt.trade_no = trade
    attempt.state = 'open'
    attempt.token = str(result.get('token') or attempt.token or '')[:32] or None
    attempt.network = str(result.get('network') or attempt.network or '')[:32] or None
    attempt.address = str(result.get('receive_address') or '')[:200] or None
    attempt.token_amount = str(result.get('actual_amount') or '')[:64] or None
    try:
        x.pay_expires = datetime.fromtimestamp(int(result['expiration_time']), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError):
        x.pay_expires = now() + timedelta(minutes=20)
    x.pay_ref = trade[:64]
    x.pay_url = result['payment_url']
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        attempt.state = 'unknown'
        db.commit()
        notify.security_once('usdt:trade-collision', '<b>USDT 收银台交易号冲突</b>\n订单：%s' % notify.e(oid))
        raise _checkout_unavailable() from None
    return x.pay_url if x.status == 'unpaid' else None


def _provider(db, provider):
    if provider == 'alipay':
        return (store.get(db, 'epay_gateway'), store.get(db, 'epay_pid'), store.get(db, 'epay_key'))
    return (store.get(db, 'epusdt_base'), store.get(db, 'epusdt_pid'), store.get(db, 'epusdt_key'))


def lock_receipt_reference(db, reference_key):
    """Order manual confirmations and gateway receipts even before either row exists."""
    db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(reference_key, 0))))


def _receive(db, provider, merchant, oid, trade, data):
    lock_receipt_reference(db, f'{provider}:receipt:{trade}')
    lookup = select(PaymentReceipt).filter_by(provider=provider, merchant=merchant, trade_no=trade).with_for_update()
    evidence = {key: str(value)[:200] for key, value in data.items() if key in PAYMENT_FIELDS}
    receipt = db.execute(lookup).scalar_one_or_none()
    if receipt is None:
        try:
            with db.begin_nested():
                receipt = PaymentReceipt(provider=provider, merchant=merchant, trade_no=trade, merchant_order=oid,
                                         local_no=oid.split('-', 1)[0], evidence=evidence, state='pending')
                db.add(receipt)
                db.flush()
        except IntegrityError:
            receipt = db.execute(lookup).scalar_one()
    if receipt.state == 'pending' and receipt.merchant_order == oid:
        # An authenticated provider can correct a notification until a financial outcome has been recorded.
        receipt.evidence = evidence
    db.commit()
    return receipt


def _review(db, receipt, reason):
    receipt.state = 'review'
    receipt.reason = reason
    receipt.reviewed_at = now()
    db.add(AuditLog(action='pay_mismatch', target=receipt.local_no,
                    detail='%s %s (%s)' % (receipt.provider, receipt.trade_no, reason)))
    notify.alert(db, '<b>已确认付款需要人工核对</b>\n订单：%s\n原因：%s' % (notify.e(receipt.local_no), notify.e(reason)))


def _defer(db, receipt):
    # A durable retry covers callbacks that arrive before the checkout response or during an upstream outage.
    receipt.next_at = now() + timedelta(minutes=2)
    if receipt.created_at < now() - timedelta(days=1):
        _review(db, receipt, 'provider_verification_incomplete')
    db.commit()
    return receipt.state != 'pending'


def _epay_proof(receipt, result):
    fields = receipt.evidence
    if not result or str(result.get('status')) != '1':
        return False
    try:
        return (str(result.get('out_trade_no')) == receipt.merchant_order
                and str(result.get('trade_no')) == receipt.trade_no
                and str(result.get('pid', receipt.merchant)) == receipt.merchant
                and str(result.get('currency', 'CNY')).upper() == 'CNY'
                and str(result.get('type', 'alipay')) == 'alipay'
                and epay.fen(result.get('money')) == epay.fen(fields.get('money')))
    except ValueError:
        return False


def _usdt_proof(receipt, attempt, x, result):
    if not result or str(result.get('status')) != '2':
        return 'pending'
    if str(result.get('trade_id')) != receipt.trade_no:
        return 'pending'
    fields = receipt.evidence
    if x is None or x.pay_method != 'usdt':
        return 'unknown_local_order'
    if attempt:
        if attempt.trade_no and attempt.trade_no != receipt.trade_no:
            return 'attempt_trade_mismatch'
        # Repair an interrupted creation only if the independent lookup identifies the merchant order.
        if not attempt.trade_no and str(result.get('order_id')) != receipt.merchant_order:
            return 'pending'
        if attempt.token and (fields.get('token') or '').lower() != attempt.token.lower():
            return 'asset_mismatch'
        if attempt.network and (fields.get('network') or result.get('network') or '').lower() != attempt.network.lower():
            return 'network_mismatch'
        if attempt.address and fields.get('receive_address') != attempt.address:
            return 'receive_address_mismatch'
        if attempt.token_amount and not epusdt.amount_at_least(fields.get('actual_amount'), attempt.token_amount):
            return 'received_amount_mismatch'
    else:
        legacy = (x.pay_refs or x.pay_ref or '').split(',')
        if receipt.trade_no not in legacy:
            return 'attempt_trade_mismatch'
    if str(result.get('order_id', receipt.merchant_order)) != receipt.merchant_order:
        return 'merchant_order_mismatch'
    if str(result.get('pid', receipt.merchant)) != receipt.merchant:
        return 'merchant_mismatch'
    if str(fields.get('currency', result.get('currency', 'USD'))).upper() != 'USD':
        return 'currency_mismatch'
    expected = attempt.amount if attempt else _cents(x)
    if not epusdt.same_amount(fields.get('amount'), expected):
        return 'amount_mismatch'
    if result.get('amount') is not None and not epusdt.same_amount(result['amount'], expected):
        return 'amount_mismatch'
    return None


def _apply(db, receipt, x):
    if x is None or x.pay_method != receipt.provider:
        _review(db, receipt, 'unknown_local_order')
        return
    manual_target = db.scalar(select(FinancialApproval.target).where(
        FinancialApproval.reference_key == f'{receipt.provider}:receipt:{receipt.trade_no}',
        FinancialApproval.approved_at.is_not(None)))
    if manual_target and manual_target != x.no:
        _review(db, receipt, 'trade_already_credited_manually')
        return
    if x.paid_at and (x.trade_no == receipt.trade_no or manual_target == x.no):
        receipt.state = 'applied'                 # receipt was originally credited before the inbox existed
        return
    if x.status not in ('unpaid', 'cancelled') or x.paid_at:
        _review(db, receipt, 'additional_receipt')
        return
    if x.status == 'cancelled' and receipt.provider == 'usdt':
        _review(db, receipt, 'cancelled_checkout')
        return
    if isinstance(x, Order) and x.status == 'cancelled' and x.discount_code:
        _review(db, receipt, 'discount_reservation_released')
        return
    try:
        with db.begin_nested():
            if isinstance(x, TopUp):
                billing.credit_topup(db, x, receipt.trade_no[:64], receipt.evidence)
            else:
                if x.status == 'cancelled':
                    x.status = 'unpaid'
                    db.add(AuditLog(action='late_payment', target=x.no))
                if isinstance(x, CardOrder):
                    cards.on_paid(db, x, receipt.trade_no[:64], receipt.evidence)
                else:
                    fulfill.on_paid(db, x, receipt.trade_no[:64], receipt.evidence)
    except fulfill.FulfillmentError:
        _review(db, receipt, 'renewal_no_longer_eligible')
        return
    except cards.CardError:
        _review(db, receipt, 'card_fulfillment_failed')
        return
    receipt.state = 'applied'


def settle_receipt(db, receipt):
    receipt_id = receipt.id
    if receipt.state != 'pending':
        return True
    gateway, merchant, key = _provider(db, receipt.provider)
    attempt = _attempt(db, receipt.provider, receipt.merchant, receipt.merchant_order)
    gateway = attempt.gateway if attempt else gateway
    if not gateway or not key or merchant != receipt.merchant:
        return _defer(db, receipt)
    evidence = receipt.evidence.copy()
    db.commit()                                    # upstream latency never holds a transaction lock
    if receipt.provider == 'alipay':
        result = epay.query(gateway, merchant, key, receipt.merchant_order)
    else:
        result = epusdt.trade_status(gateway, receipt.trade_no)
    receipt = db.execute(select(PaymentReceipt).where(PaymentReceipt.id == receipt_id).with_for_update()
                         .execution_options(populate_existing=True)).scalar_one()
    if receipt.state != 'pending':
        db.commit()
        return True
    if receipt.evidence != evidence:
        return _defer(db, receipt)
    x = _transaction(db, receipt.local_no, lock=True)
    attempt = _attempt(db, receipt.provider, merchant, receipt.merchant_order)
    if receipt.provider == 'alipay':
        if not _epay_proof(receipt, result):
            return _defer(db, receipt)
        reason = 'amount_mismatch' if x is not None and epay.fen(receipt.evidence['money']) != _cny(x) else None
    else:
        reason = _usdt_proof(receipt, attempt, x, result)
        if reason == 'pending':
            return _defer(db, receipt)
    if reason:
        _review(db, receipt, reason)
    else:
        if attempt and not attempt.trade_no:
            try:
                with db.begin_nested():
                    attempt.trade_no = receipt.trade_no
                    attempt.state = 'open'
                    db.flush()
            except IntegrityError:
                _review(db, receipt, 'attempt_trade_collision')
                db.commit()
                return True
        _apply(db, receipt, x)
    db.commit()
    mailer.kick()
    return True


def settle_usdt(db: DB, raw: bytes):
    if len(raw) > 20000:
        return False
    try:
        data = epusdt.parse_notify(raw)
    except (ValueError, RecursionError):
        return False
    _, merchant, key = _provider(db, 'usdt')
    oid, trade = data.get('order_id', ''), data.get('trade_id', '')
    if not (merchant and data.get('pid') == merchant and data.get('status') == '2'
            and MERCHANT_ORDER.fullmatch(oid) and TRADE_NUMBER.fullmatch(trade) and epusdt.verify(data, key)):
        return False
    receipt = _receive(db, 'usdt', merchant, oid, trade, data)
    if receipt.merchant_order != oid:
        return False
    return settle_receipt(db, receipt)


def settle_epay(db: DB, params: dict):
    _, merchant, key = _provider(db, 'alipay')
    no, trade = str(params.get('out_trade_no') or ''), str(params.get('trade_no') or '')
    if not (key and merchant and str(params.get('pid')) == merchant and params.get('trade_status') == 'TRADE_SUCCESS'
            and params.get('type', 'alipay') == 'alipay' and str(params.get('currency', 'CNY')).upper() == 'CNY'
            and ORDER_NUMBER.fullmatch(no) and TRADE_NUMBER.fullmatch(trade) and epay.verify(params, key)):
        return False, None
    try:
        if epay.fen(params.get('money')) <= 0:
            return False, None
    except ValueError:
        return False, None
    receipt = _receive(db, 'alipay', merchant, no, trade, params)
    if receipt.merchant_order != no:
        return False, None
    return settle_receipt(db, receipt), None


def reconcile_pending(db):
    """Lease one due receipt. Another worker can resume after the lease passes."""
    query = (select(PaymentReceipt).where(PaymentReceipt.state == 'pending', PaymentReceipt.next_at <= now())
             .order_by(PaymentReceipt.next_at).limit(1).with_for_update(skip_locked=True))
    receipt = db.execute(query).scalar_one_or_none()
    if receipt:
        receipt.next_at = now() + timedelta(minutes=2)
        db.commit()
        settle_receipt(db, receipt)
