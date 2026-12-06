"""The public API's response shapes, for GET /api/v1/openapi.json and for the AI guide. They describe what v1.py
returns. tests/test_hardening.py and tests/test_api_shop.py validate responses and check documented routes."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _M(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Debt(_M):
    amount: int = Field(description='Unpaid amount in US cents (0 when the balance is not negative)')
    since: str | None = Field(description='When the balance went below zero (ISO 8601)')
    due_at: str | None = Field(description='Pay the debt before this time, or new orders and renewals stop')
    overdue: bool = Field(description='true: new orders and renewals return 402 account_overdue until the balance is back at 0')


class Account(_M):
    email: str
    currency: Literal['USD']
    balance: int = Field(description='US cents; can be negative down to -credit_limit')
    credit_limit: int = Field(description='US cents the balance may go below zero')
    available: int = Field(description='balance + credit_limit, available for machine purchases and renewals. Shop purchases use balance alone.')
    debt: Debt


class Spec(_M):
    sku: str = Field(description='Configuration id, e.g. mac-mini_m4_10c10g_16gb_256gb')
    model: str = Field(description='"Mac mini" or "Mac Studio"')
    chip: str
    cpu_cores: int
    gpu_cores: int
    memory_gb: int
    storage_gb: int


class AiItem(_M):
    provider: str = Field(description='"claude"; the providers on sale are listed in GET /catalog')
    tier: int = Field(description='1 = the first tier listed in GET /catalog for this provider')
    name: str
    ban_protection: bool
    status: Literal['pending', 'active'] | None = Field(None, description='Devices only: whether we have set it up on the machine yet')


class Amounts(_M):
    currency: Literal['USD']
    machine_monthly: int = Field(description='Machine rent per month before the term discount, US cents')
    rent: int = Field(description='Machine rent for the whole term after the term discount, US cents')
    ai_monthly: int = Field(description='AI subscriptions per month, US cents')
    discount: int = Field(description='Taken off the rent, US cents: by the discount code, or by your account discount when that takes '
                                       'off more (the two are not added together)')
    ai_discount: int = Field(description='Taken off the AI subscriptions by your account discount, US cents (0 without one)')
    total: int = Field(description='Charged from the balance, US cents: rent - discount + ai_monthly x months - ai_discount')


class Order(_M):
    no: str = Field(description='Order number, e.g. MB20261203482913')
    reference: str | None = Field(description='Your own id, as you sent it')
    type: Literal['new', 'renew']
    status: Literal['unpaid', 'cancelled', 'preorder', 'delivered', 'refunded'] = Field(
        description='API orders are paid at once: delivered (machine ready) or preorder (paid, machine within preorder_hours)')
    spec: Spec
    months: int
    ai: list[AiItem]
    amounts: Amounts
    discount_code: str | None
    pay_method: Literal['balance', 'alipay', 'usdt', 'wxpay', 'manual'] = Field(description='Always balance for orders placed through the API')
    device_id: int | None
    created_at: str
    paid_at: str | None
    delivered_at: str | None
    preorder_deadline: str | None = Field(description='Pre-orders: the machine will be ready by this time')


class Connection(_M):
    ip: str | None
    ssh_user: str | None
    uu_code: str | None = Field(description='UU Remote device code')
    sunlogin_id: str | None = Field(description='Sunlogin (向日葵) id')
    ssh_password: str | None = Field(None, description='Requires the secret scope or a compatibility trade key')
    uu_password: str | None = Field(None, description='Requires the secret scope or a compatibility trade key')
    sunlogin_code: str | None = Field(None, description='Requires the secret scope or a compatibility trade key')


class Device(_M):
    id: int
    status: Literal['pending', 'active', 'expired', 'released'] = Field(
        description='pending: pre-order waiting for a machine; active: usable; expired: rental ended (data kept a few days); released: gone')
    spec: Spec
    ai: list[AiItem]
    order_no: str | None
    starts_at: str | None
    ends_at: str | None
    connection: Connection | None = Field(description='Only while active')


class OrderResult(_M):
    order: Order
    device: Device | None
    account: Account


class OrderDetail(_M):
    order: Order
    device: Device | None


class OrderList(_M):
    data: list[Order]
    has_more: bool = Field(description='true: ask again with starting_after = the last order\'s "no"')


class DeviceList(_M):
    data: list[Device]


class Txn(_M):
    id: int
    type: Literal['topup', 'charge', 'refund', 'adjust']
    amount: int = Field(description='Signed US cents: + money in, - money out')
    balance_after: int
    order_no: str | None
    note: str | None
    created_at: str


class TxnList(_M):
    data: list[Txn]
    has_more: bool = Field(description='true: ask again with starting_after = the last line\'s "id"')


class CatalogMachine(_M):
    sku: str
    model: str
    chip: str
    cpu_cores: int
    gpu_cores: int
    memory_gb: int
    storage_gb: int
    monthly: int = Field(description='US cents per month for a 1-month term')
    in_stock: int = Field(description='Machines free right now: 0 means an order becomes a pre-order (only with allow_preorder)')


class Term(_M):
    months: int
    rent_multiplier: float = Field(description='rent = monthly x months x this, rounded half up to the cent')


class CatalogAi(_M):
    provider: str = Field(description='"claude"')
    tier: int
    name: str
    monthly: int = Field(description='US cents per month')
    ban_protection_monthly: int = Field(description='US cents per month extra with ban_protection')


class Catalog(_M):
    currency: Literal['USD']
    terms: list[Term]
    ai: list[CatalogAi]
    machines: list[CatalogMachine]
    preorder_hours: int


class Quote(_M):
    spec: Spec
    months: int
    in_stock: int
    amounts: Amounts
    account: Account


class DryRun(_M):
    dry_run: Literal[True]
    type: Literal['new', 'renew']
    device_id: int | None
    spec: Spec
    months: int
    in_stock: int
    would_be: Literal['delivered', 'preorder'] = Field(description='What the real request would give')
    amounts: Amounts
    balance_after: int = Field(description='The balance after the real request, US cents')
    account: Account


class FieldProblem(_M):
    field: str = Field(description='e.g. "month" (an unknown field) or "ai[0].tier"')
    problem: str


class Error(_M):
    error: str = Field(description='A code for your program to check; see the error table in the guide')
    message: str = Field(description='What went wrong and what to do, in English')
    fields: list[FieldProblem] | None = Field(None, description='Which fields are wrong, when that is the problem')


class DeviceAction(_M):
    ok: Literal[True]
    device: Device


class Webhook(_M):
    id: int
    url: str
    events: list[str] = Field(description='The events this endpoint gets; empty = all')
    all_events: bool
    enabled: bool
    disabled_reason: str | None = Field(description='Why it was switched off (50 failed deliveries in a row, or by support)')
    failures_in_a_row: int
    last_success_at: str | None
    last_error: str | None
    created_at: str | None


class WebhookCreated(Webhook):
    secret: str = Field(description='whsec_…: the signing secret. Shown only in this answer: store it now')


class WebhookList(_M):
    data: list[Webhook]
    events: list[str] = Field(description='Every event name you can subscribe to')


class Delivery(_M):
    id: str = Field(description='The event id (Macyun-Delivery header); the same on every retry')
    event: str
    status: Literal['queued', 'sent', 'failed']
    attempts: int
    replays: int = Field(description='Number of operator-requested replay rounds')
    response_code: int | None
    error: str | None
    created_at: str
    sent_at: str | None


class DeliveryList(_M):
    data: list[Delivery]


class Ok(_M):
    ok: Literal[True]


class TestSent(_M):
    ok: Literal[True]
    event_id: str


class ShopSku(_M):
    id: int = Field(description='Send this as sku_id to buy this option')
    label: str = Field(description='The option, e.g. "1 month"')
    price: int = Field(description='US cents each')
    max_qty: int = Field(description='The most one order may contain')
    state: Literal['in', 'pre', 'out'] = Field(description='in: delivered at once · pre: sold as a pre-order (allow_preorder) · out: not for sale now')
    in_stock: int = Field(description='Items free right now')
    preorder_hours: int | None = Field(description='Pre-orders are delivered within this many hours; null when the option takes no pre-orders')


class ShopProduct(_M):
    slug: str
    category: Literal['activation', 'account', 'other'] = Field(description='activation: Claude activated on your own account · '
                                                                             'account: a ready-made account')
    brand: str
    name: str
    region: str | None = Field(description='Who or where it is for, e.g. "Personal plan"')
    skus: list[ShopSku]


class ShopCatalog(_M):
    currency: Literal['USD']
    products: list[ShopProduct]


class ShopOrderProduct(_M):
    slug: str | None
    name: str


class ShopOrderSku(_M):
    id: int
    label: str


class ShopOrder(_M):
    no: str = Field(description='Shop order number, e.g. CD20261205123456')
    reference: str | None = Field(description='Your own id, as you sent it')
    status: Literal['delivered', 'preorder', 'refunded', 'unpaid', 'cancelled'] = Field(
        description='delivered: read the items with POST /shop/orders/{no}/reveal · preorder: paid, waiting for stock')
    product: ShopOrderProduct
    sku: ShopOrderSku
    qty: int
    price: int = Field(description='US cents each')
    total: int = Field(description='Charged from the balance, US cents')
    currency: Literal['USD']
    pay_method: Literal['balance', 'alipay', 'usdt', 'wxpay', 'manual'] = Field(description='Always balance for orders placed through the API')
    created_at: str | None
    paid_at: str | None
    delivered_at: str | None
    preorder_deadline: str | None = Field(description='Pre-orders: delivered by this time')
    revealed: bool = Field(description='true once the items were shown (on the website or through the API)')


class ShopOrderResult(_M):
    shop_order: ShopOrder
    account: Account


class ShopOrderDetail(_M):
    shop_order: ShopOrder


class ShopOrderList(_M):
    data: list[ShopOrder]
    has_more: bool = Field(description='true: ask again with starting_after = the last order\'s "no"')


class ShopDryRun(_M):
    dry_run: Literal[True]
    sku: ShopOrderSku
    qty: int
    price: int
    total: int
    currency: Literal['USD']
    in_stock: int
    would_be: Literal['delivered', 'preorder'] = Field(description='What the real request would give')
    balance_after: int = Field(description='The balance after the real request, US cents')
    account: Account


class ShopItems(_M):
    no: str
    items: list[str] = Field(description='What was bought, one entry per item: an activation code or the account details, as text')


class WebhookDevice(Device):
    connection: None = Field(description='All device notifications send null here')


class DeviceEventData(_M):
    device: WebhookDevice


class ExpiringEventData(DeviceEventData):
    days_left: Literal[1, 3, 7]


class PaidEventData(_M):
    order: Order


class RefundedOrder(Order):
    refunded: int = Field(gt=0, description='Cumulative amount refunded for this order in US cents')


class Refund(_M):
    amount: int = Field(gt=0, description='Amount of this refund in US cents')
    to: Literal['balance', 'original']


class RefundedEventData(_M):
    order: RefundedOrder
    refund: Refund


class PingEventData(_M):
    webhook_id: int


EVENT_DATA = {
    'order.paid': PaidEventData,
    'device.ready': DeviceEventData,
    'device.renewed': DeviceEventData,
    'device.expiring': ExpiringEventData,
    'device.expired': DeviceEventData,
    'device.released': DeviceEventData,
    'device.reset': DeviceEventData,
    'order.refunded': RefundedEventData,
    'shop_order.delivered': ShopOrderDetail,
    'ping': PingEventData,
}


def webhook_operations():
    """OpenAPI 3.1 outgoing POSTs to the URL registered by the subscriber."""
    operations = {}
    for event, data in EVENT_DATA.items():
        event_name = {'type': 'string', 'const': event}
        envelope = {
            'type': 'object',
            'properties': {
                'id': {'type': 'string', 'description': 'Delivery identifier, stable across retries and replays'},
                'event_id': {'type': 'string', 'description': 'Shared across subscriptions. Older queued payloads may omit it.'},
                'type': event_name,
                'created_at': {'type': 'string', 'format': 'date-time'},
                'data': {'$ref': '#/components/schemas/' + data.__name__},
            },
            'required': ['id', 'type', 'created_at', 'data'],
        }
        operations[event] = {'post': {
            'summary': 'Receive ' + event,
            'security': [{'webhookSignature': []}],
            'parameters': [
                {'name': 'Macyun-Event', 'in': 'header', 'required': True, 'schema': event_name},
                {'name': 'Macyun-Delivery', 'in': 'header', 'required': True, 'schema': {'type': 'string'},
                 'description': 'Matches the id in the body'},
                {'name': 'Macyun-Signature', 'in': 'header', 'required': True,
                 'schema': {'type': 'string', 'pattern': '^t=[0-9]+,v1=[0-9a-f]{64}$'}},
            ],
            'requestBody': {'required': True, 'content': {'application/json': {'schema': envelope}}},
            'responses': {'2XX': {'description': 'Delivery accepted by the subscriber within 10 seconds'}},
        }}
    return operations


# (method, path) -> (status, model, summary)
RESPONSES = {
    ('get', '/api/v1/account'): (200, Account, 'Balance, credit line and debt'),
    ('get', '/api/v1/catalog'): (200, Catalog, 'Configurations, prices, stock, terms and AI subscriptions'),
    ('post', '/api/v1/quote'): (200, Quote, 'Price a configuration without ordering'),
    ('post', '/api/v1/orders'): (201, OrderResult, 'Order a machine, paid from the balance (or check it with dry_run)'),
    ('get', '/api/v1/orders'): (200, OrderList, 'List orders, newest first'),
    ('get', '/api/v1/orders/{no}'): (200, OrderDetail, 'One order and its device'),
    ('get', '/api/v1/devices'): (200, DeviceList, 'List devices (rentals), newest first'),
    ('get', '/api/v1/devices/{device_id}'): (200, Device, 'One device'),
    ('post', '/api/v1/devices/{device_id}/renew'): (201, OrderResult, 'Renew a device, paid from the balance (or check it with dry_run)'),
    ('get', '/api/v1/transactions'): (200, TxnList, 'Balance history, newest first'),
    ('post', '/api/v1/devices/{device_id}/reboot'): (200, DeviceAction, 'Restart the Mac'),
    ('post', '/api/v1/devices/{device_id}/reset'): (200, DeviceAction, 'Erase the user account and start fresh, with new passwords'),
    ('get', '/api/v1/webhooks'): (200, WebhookList, 'Your webhook endpoints'),
    ('post', '/api/v1/webhooks'): (201, WebhookCreated, 'Add a webhook endpoint (the answer holds its signing secret)'),
    ('delete', '/api/v1/webhooks/{hid}'): (200, Ok, 'Delete a webhook endpoint'),
    ('post', '/api/v1/webhooks/{hid}/test'): (200, TestSent, 'Send a ping event to an endpoint'),
    ('get', '/api/v1/webhooks/{hid}/deliveries'): (200, DeliveryList, 'The last 50 deliveries to an endpoint'),
    ('post', '/api/v1/webhooks/{hid}/deliveries/{event_id}/replay'): (200, Delivery, 'Replay a failed delivery with its original ID'),
    ('get', '/api/v1/shop/products'): (200, ShopCatalog, 'Claude activation and accounts for sale, with options, prices and stock'),
    ('post', '/api/v1/shop/orders'): (201, ShopOrderResult, 'Buy from the shop, paid from the balance (or check it with dry_run)'),
    ('get', '/api/v1/shop/orders'): (200, ShopOrderList, 'List shop orders, newest first'),
    ('get', '/api/v1/shop/orders/{no}'): (200, ShopOrderDetail, 'One shop order'),
    ('post', '/api/v1/shop/orders/{no}/reveal'): (200, ShopItems, 'Show what a delivered shop order contains (counts as delivery)'),
}
MODELS = [Account, Catalog, Quote, OrderResult, OrderDetail, OrderList, Device, DeviceList, TxnList, DryRun, Error, DeviceAction, Webhook,
          WebhookCreated, WebhookList, DeliveryList, Ok, TestSent, ShopCatalog, ShopOrderResult, ShopOrderDetail, ShopOrderList, ShopDryRun,
          ShopItems, PaidEventData, DeviceEventData, ExpiringEventData, RefundedEventData, PingEventData]
