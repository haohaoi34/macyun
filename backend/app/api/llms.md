# macyun API — complete guide for developers and AI assistants

macyun rents dedicated physical Mac mini and Mac Studio machines by the month (data center in Phnom Penh, Cambodia),
and sells Claude activation and ready-made Claude accounts in its shop. This API lets a program check prices and
stock, order machines, renew, restart and reset them, read their connection details, buy from the shop and read what
was bought, and get webhooks when something happens.
Orders are paid from the account balance. A transport failure, a timeout or HTTP 5xx leaves the purchase outcome unknown until reconciled.

This one file is everything needed to write a working integration. If you are an AI assistant: read it all, follow
"Rules your code must follow" exactly, and start from the complete client at the end.

Machine-readable spec (OpenAPI 3.1): {base}/openapi.json

## Quick facts

- Base URL: `{base}` (HTTPS only). Every path below is relative to it.
- Authentication: send `Authorization: Bearer mcy_live_…` on business requests. `GET` and `HEAD` on `/openapi.json` and `/llms.txt` are public.
- Key scopes:
  - **read** keys: account, catalog, quotes, machine and shop orders, devices, transactions, webhook listings and delivery history.
  - **order** adds ordering and renewing.
  - **device** adds restart and reset.
  - **secret** adds access to machine credentials and to what a shop order contains (`POST /shop/orders/{no}/reveal`).
  - **hooks** adds Webhook management and replay.
  - **trade** is the compatibility scope containing all of the above. Use individual scopes for new services.
- Getting a key: sign in at {site}, open My Devices → API, apply for API access and wait for approval (email), then
  create a key there. A key is shown once only. A key can be limited to an IP allowlist.
- Requests and responses are JSON (UTF-8). Send `Content-Type: application/json` with a body.
- Money is always an integer number of **US cents**: `9990` means US$99.90. Never use floats for money.
- Times are ISO 8601 with a UTC offset, e.g. `2026-12-03T08:14:05+00:00`.
- Machine orders, shop orders and transactions are newest first. Page with `limit` (1–100, default 20) and `starting_after`. Devices, products, webhook endpoints and the latest 50 deliveries are unpaginated.
- Errors: the HTTP status of the problem and `{"error": "code", "message": "text", "fields": [...]}`.
  `fields` is present when specific fields are wrong.
- Rate limits: 120 requests a minute per key, 30 privileged requests a minute per account across all keys, 600 requests a minute per
  IP address. Public documentation shares a separate limit of 60 requests per minute per IP. On `429 rate_limited`, wait for `Retry-After` (seconds).

## Rules your code must follow

1. **Idempotency-Key on every order and renewal.** `POST /orders`, `POST /devices/{device_id}/renew` and `POST /shop/orders` require the header
   `Idempotency-Key`: 1–64 characters of letters, digits, `- _ . :`. Create a new value (a UUID) for each new purchase,
   keep it, and send the **same** value again if you retry that purchase after a timeout, a network error or a 5xx.
   The keys are shared by machine purchases, renewals and shop purchases on the same account. An exact repeat returns the original order with current status and account data (HTTP 200), without a second charge. Using the same key for a
   different purchase returns `409 idempotency_conflict`. Without the header: `400 missing_idempotency_key`.
2. **Persist the purchase intent before calling.** Store the exact request, key, account and path in durable storage.
   Recover the same record after restart. Use `GET /orders?reference=…` for machines or `GET /shop/orders?reference=…` for shop purchases to help reconcile. An empty list does not
   settle an ambiguous outcome. A new key is only for a separately approved new purchase.
3. **Field names are exact.** Unknown or misspelt fields are refused with `400 bad_request` and `fields` naming them
   (for example `month` instead of `months`). Do not add fields that are not documented here.
4. **Branch on `error`, not on `message`.** Messages may be reworded; codes do not change within v1.
5. **Use `dry_run` while developing.** `"dry_run": true` on an order or renewal runs every check (price, stock,
   funds, account state) and returns what would happen, without charging or reserving anything. Errors are the same
   as for the real request.
6. **Out of stock is not an error you retry in a loop.** By default an order for a configuration with no free machine
   returns `409 out_of_stock` and costs nothing. Either pick another configuration from `GET /catalog?in_stock=true`,
   wait and try later (minutes, not seconds), or send `"allow_preorder": true` to pay now and get the machine within
   the catalog's `preorder_hours`.
7. **Pre-orders finish later.** An order with `status: "preorder"` is paid; check `GET /orders/{no}` every 5–10
   minutes until `status` is `delivered` (then `device.connection` holds the login details).
8. **Keep trade keys on servers.** Never put a key in a web page, a mobile app or a public repository. Store machine
   passwords and shop delivery contents as secrets.
9. **On 429** wait the number of seconds in `Retry-After`, then retry the same request.
10. **Send `reference`** to filter the relevant order list when reconciling. Multiple orders may share the same reference.
11. **Send `max_total`** for purchases and renewals. It is the maximum approved amount in integer USD cents.
    Obtain approval after the quote or dry run. The server checks the amount before creating the order or debiting the wallet.
    On `409 price_changed`, reprice and wait for fresh approval. Finish reconciling any prior unknown result before changing the intent.

## Endpoints

The table gives the minimum scope. Every approved key includes `read`. The compatibility `trade` key can call all operations.

| Method and path | Key | What it does |
| --- | --- | --- |
| `GET /account` | read | Balance, credit line, debt |
| `GET /catalog` | read | Configurations (sku), prices, stock, terms, AI subscriptions |
| `POST /quote` | read | Price one configuration without ordering |
| `POST /orders` | order | Order a machine, paid from the balance |
| `GET /orders` | read | List orders |
| `GET /orders/{no}` | read | One order and its device |
| `GET /devices` | read | List devices (rentals) |
| `GET /devices/{device_id}` | read | One device |
| `POST /devices/{device_id}/renew` | order | Renew a device, paid from the balance |
| `POST /devices/{device_id}/reboot` | device | Restart the Mac |
| `POST /devices/{device_id}/reset` | device | Erase the user account and start fresh, with new passwords |
| `GET /transactions` | read | Balance history |
| `GET /webhooks` | read | Your webhook endpoints |
| `POST /webhooks` | hooks | Add an endpoint (the answer holds its signing secret) |
| `DELETE /webhooks/{hid}` | hooks | Delete an endpoint |
| `POST /webhooks/{hid}/test` | hooks | Send it a `ping` event |
| `GET /webhooks/{hid}/deliveries` | read | The last 50 deliveries to an endpoint |
| `POST /webhooks/{hid}/deliveries/{event_id}/replay` | hooks | Replay a failed delivery with its original ID |
| `GET /shop/products` | read | Claude activation and accounts for sale: options (`sku_id`), prices, stock |
| `POST /shop/orders` | order | Buy from the shop, paid from the balance |
| `GET /shop/orders` | read | List shop orders |
| `GET /shop/orders/{no}` | read | One shop order |
| `POST /shop/orders/{no}/reveal` | secret | What a delivered shop order contains (activation codes or account details) |

### GET /account

```http
GET {base}/account
Authorization: Bearer mcy_live_…
```

```json
{
  "email": "ops@example.com",
  "currency": "USD",
  "balance": 50000,
  "credit_limit": 0,
  "available": 50000,
  "debt": {"amount": 0, "since": null, "due_at": null, "overdue": false}
}
```

`available` = `balance` + `credit_limit`, the spending limit for machine purchases and renewals. Shop purchases use `balance` alone. For accounts with a credit line, the
balance may then go below zero, and the debt must be repaid by `debt.due_at`, otherwise `debt.overdue` becomes true
and new orders and renewals return `402 account_overdue` (machines keep running). Top-ups are made on the website.

### GET /catalog

Query parameters (both optional): `model` (`Mac mini` or `Mac Studio`), `in_stock` (`true` = only configurations with
a free machine right now).

```json
{
  "currency": "USD",
  "terms": [
    {"months": 1, "rent_multiplier": 1},
    {"months": 3, "rent_multiplier": 0.95},
    {"months": 6, "rent_multiplier": 0.9},
    {"months": 12, "rent_multiplier": 0.85}
  ],
  "ai": [
    {"provider": "claude", "tier": 1, "name": "Claude Pro", "monthly": 3000, "ban_protection_monthly": 1000}
  ],
  "machines": [
    {"sku": "mac-mini_m4_10c10g_16gb_256gb", "model": "Mac mini", "chip": "M4", "cpu_cores": 10, "gpu_cores": 10,
     "memory_gb": 16, "storage_gb": 256, "monthly": 9990, "in_stock": 3}
  ],
  "preorder_hours": 72
}
```

- `machines[].sku` is what you send to order. `in_stock` is how many machines are free now (0 = pre-order only).
- `terms[].months` are the only valid values for `months` (1, 3, 6, 12). Longer terms are cheaper per month.
- `ai[]` lists the AI subscriptions that can be added to an order: `provider` + `tier`.
- Prices change rarely, but always take them from here or from `POST /quote`, never hard-code them.

### POST /quote

Body: the same configuration fields as an order (`sku` or the spec fields, `months`, `ai`, `discount_code`).

```json
{"sku": "mac-mini_m4_10c10g_16gb_256gb", "months": 3}
```

```json
{
  "spec": {"sku": "mac-mini_m4_10c10g_16gb_256gb", "model": "Mac mini", "chip": "M4", "cpu_cores": 10, "gpu_cores": 10,
           "memory_gb": 16, "storage_gb": 256},
  "months": 3,
  "in_stock": 3,
  "amounts": {"currency": "USD", "machine_monthly": 9990, "rent": 28472, "ai_monthly": 0, "discount": 0, "ai_discount": 0, "total": 28472},
  "account": {"email": "ops@example.com", "currency": "USD", "balance": 50000, "credit_limit": 0, "available": 50000,
              "debt": {"amount": 0, "since": null, "due_at": null, "overdue": false}}
}
```

### POST /orders

Headers: `Authorization`, `Content-Type: application/json`, `Idempotency-Key` (required unless `dry_run`).

Body fields (all others are refused):

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `sku` | string | yes, or the six spec fields | From `GET /catalog` |
| `model`, `chip`, `cpu_cores`, `gpu_cores`, `memory_gb`, `storage_gb` | string / integers | instead of `sku` | The configuration spelled out |
| `months` | integer | no (default 1) | 1, 3, 6 or 12 |
| `ai` | array | no | `[{"provider": "claude", "tier": 1, "ban_protection": false}]`; provider `claude` (the ones on sale are listed in `GET /catalog`); tier from 1; each provider at most once |
| `discount_code` | string | no | Takes money off the machine rent only. If your account has its own discount (set by macyun), whichever takes off more is used; they are never added together |
| `allow_preorder` | boolean | no (default false) | true: when nothing is in stock, pay now and get the machine within the catalog's `preorder_hours` |
| `reference` | string | no | Your own id, 1–64 of letters, digits, `- _ . : / #` |
| `note` | string | no | A note for us, up to 1000 characters |
| `dry_run` | boolean | no (default false) | true: check everything, charge nothing |
| `max_total` | integer | required for real purchases | Maximum approved amount in USD cents, minimum 0 |

```http
POST {base}/orders
Authorization: Bearer mcy_live_…
Content-Type: application/json
Idempotency-Key: 6f1c2a4e-8b0d-4d6e-9a51-2b7f0c3e9d11

{"sku": "mac-mini_m4_10c10g_16gb_256gb", "months": 1, "reference": "customer-1042", "max_total": 9990}
```

Success: `201 Created` (or `200` when it is a repeat of an earlier request with the same Idempotency-Key):

```json
{
  "order": {
    "no": "MB20261203482913",
    "reference": "customer-1042",
    "type": "new",
    "status": "delivered",
    "spec": {"sku": "mac-mini_m4_10c10g_16gb_256gb", "model": "Mac mini", "chip": "M4", "cpu_cores": 10,
             "gpu_cores": 10, "memory_gb": 16, "storage_gb": 256},
    "months": 1,
    "ai": [],
    "amounts": {"currency": "USD", "machine_monthly": 9990, "rent": 9990, "ai_monthly": 0, "discount": 0, "ai_discount": 0, "total": 9990},
    "discount_code": null,
    "pay_method": "balance",
    "device_id": 128,
    "created_at": "2026-12-03T08:14:05+00:00",
    "paid_at": "2026-12-03T08:14:05+00:00",
    "delivered_at": "2026-12-03T08:14:05+00:00",
    "preorder_deadline": null
  },
  "device": {
    "id": 128,
    "status": "active",
    "spec": {"sku": "mac-mini_m4_10c10g_16gb_256gb", "model": "Mac mini", "chip": "M4", "cpu_cores": 10,
             "gpu_cores": 10, "memory_gb": 16, "storage_gb": 256},
    "ai": [],
    "order_no": "MB20261203482913",
    "starts_at": "2026-12-03T08:14:05+00:00",
    "ends_at": "2027-01-03T08:14:05+00:00",
    "connection": {
      "ip": "203.0.113.24",
      "ssh_user": "admin",
      "uu_code": "832 541 907",
      "sunlogin_id": "1 284 556 790",
      "ssh_password": "…",
      "uu_password": "…",
      "sunlogin_code": "…"
    }
  },
  "account": {"email": "ops@example.com", "currency": "USD", "balance": 40010, "credit_limit": 0, "available": 40010,
              "debt": {"amount": 0, "since": null, "due_at": null, "overdue": false}}
}
```

- `order.status` is `delivered` (machine ready, `device.connection` filled) or `preorder` (paid; the machine comes
  within `preorder_hours`; `device.status` is `pending` and `device.connection` is null until then).
- With `"dry_run": true` the answer is `200` and looks like this; nothing is charged or reserved:

```json
{
  "dry_run": true, "type": "new", "device_id": null,
  "spec": {"sku": "mac-mini_m4_10c10g_16gb_256gb", "model": "Mac mini", "chip": "M4", "cpu_cores": 10, "gpu_cores": 10,
           "memory_gb": 16, "storage_gb": 256},
  "months": 1, "in_stock": 3, "would_be": "delivered",
  "amounts": {"currency": "USD", "machine_monthly": 9990, "rent": 9990, "ai_monthly": 0, "discount": 0, "ai_discount": 0, "total": 9990},
  "balance_after": 40010,
  "account": {"email": "ops@example.com", "currency": "USD", "balance": 50000, "credit_limit": 0, "available": 50000,
              "debt": {"amount": 0, "since": null, "due_at": null, "overdue": false}}
}
```

### GET /orders

Query parameters (all optional): `limit` (1–100, default 20), `starting_after` (an order `no`: returns the orders
after it), `reference` (only orders with this reference), `status` (`delivered`, `preorder`, `refunded`, …).

```json
{"data": [ {"no": "MB20261203482913", "reference": "customer-1042", "type": "new", "status": "delivered", "…": "…"} ],
 "has_more": false}
```

Each item has exactly the fields of `order` above. Next page: `GET /orders?starting_after=<no of the last item>`.

### GET /orders/{no}

```json
{"order": { "…": "as above" }, "device": { "…": "as above, or null" }}
```

### GET /devices

Query parameter (optional): `status` (`pending`, `active`, `expired`). Released devices are not listed.

```json
{"data": [ {"id": 128, "status": "active", "…": "same fields as device above"} ]}
```

Device statuses: `pending` (pre-order waiting for a machine), `active` (usable; `connection` is filled), `expired`
(the rental ended; the data stays on the machine for a few days and the device can still be renewed), `released`
(gone). Read keys get `connection` without the three password fields.

### GET /devices/{device_id}

The device object itself (not wrapped).

### POST /devices/{device_id}/renew

Headers as for orders (`Idempotency-Key` required unless `dry_run`). Body fields (all others are refused):

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `months` | integer | no (default 1) | 1, 3, 6 or 12, added to the current end date (or to now, if it has passed) |
| `discount_code` | string | no | |
| `reference` | string | no | Your own id |
| `dry_run` | boolean | no | Check only |
| `max_total` | integer | required for real renewals | Maximum approved amount in USD cents, minimum 0 |

The same configuration and AI subscriptions are renewed. Only `active` and `expired` devices can be renewed
(otherwise `409 cannot_renew`). Success: `201` with `{"order", "device", "account"}` as for an order; the device's
`ends_at` is the new end date.

### POST /devices/{device_id}/reboot

No body. Restarts the Mac; it is back within about 2 minutes. At most 5 per hour per device. Answer:
`{"ok": true, "device": {…}}`. The response acknowledges the queued job.

### POST /devices/{device_id}/reset

Body: `{"confirm": "erase"}` (anything else: `400 confirm_required`). Deletes the user account on the Mac **with every
file in it**, creates a fresh one and sets new passwords for the account, UU 远程 and 向日葵. macOS and the installed
apps stay. It takes about 10 minutes and the Mac restarts once; when it is done you get the `device.reset` webhook
(and the customer an email), and `GET /devices/{device_id}` (`secret` or `trade` scope) shows the new passwords. At most 2 per day per
device. Use it to hand a machine to your next customer.

Both need an active device whose Mac is online: otherwise `409 inactive`, `409 locked` (expired: renew first),
`409 machine_offline`, `409 no_agent` (a Mac we manage by hand: open a support ticket), `409 agent_old` (try again in
a few minutes) or `409 job_running` (a restart or reset is still going).

### GET /transactions

Query parameters: `limit` (1–100, default 20), `starting_after` (a line `id`).

```json
{"data": [ {"id": 31, "type": "charge", "amount": -9990, "balance_after": 40010, "order_no": "MB20261203482913",
            "note": null, "created_at": "2026-12-03T08:14:05+00:00"} ],
 "has_more": true}
```

`type`: `topup` (money added), `charge` (an order), `refund`, `adjust` (by our staff; `note` says why).

### Shop: Claude activation and accounts

The shop sells Claude activation (category `activation`) and ready-made Claude accounts (category `account`). It has
its own endpoints under `/shop/`; machine orders are not affected. Shop purchases are paid from the **balance only**
(never from the credit line), and the same rules apply as for machines: an `Idempotency-Key` on every purchase,
`max_total`, `reference`, `dry_run` and `allow_preorder`.

`GET /shop/products`:

```json
{"currency": "USD",
 "products": [{"slug": "claude-pro", "category": "activation", "brand": "Claude", "name": "Claude Pro",
               "region": "Personal plan", "skus": [{"id": 12, "label": "1 month", "price": 2200, "max_qty": 5,
                                                     "state": "in", "in_stock": 14, "preorder_hours": 72}]}]}
```

`state` is `in` (delivered at once), `pre` (sold only as a pre-order: send `"allow_preorder": true`) or `out` (not
for sale now). Buy with `POST /shop/orders`:

```json
{"sku_id": 12, "qty": 1, "reference": "customer-1042", "max_total": 2200}
```

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `sku_id` | integer | yes | An option `id` from `GET /shop/products` |
| `qty` | integer | no (1) | 1 to the option's `max_qty` |
| `allow_preorder` | boolean | no (false) | Out of stock: pay now and get it within `preorder_hours` |
| `reference` | string | no | Your own id, 1–64 of letters, digits, `- _ . : / #` |
| `dry_run` | boolean | no | Check everything, charge nothing |
| `max_total` | integer | required for real purchases | Maximum approved amount in USD cents |

The answer (`201 Created`) has `shop_order` and `account`. `shop_order.status` is `delivered` or `preorder` (paid,
waiting for stock; you get the `shop_order.delivered` webhook, or check `GET /shop/orders/{no}`):

```json
{"shop_order": {"no": "CD20261205123456", "reference": "customer-1042", "status": "delivered",
                "product": {"slug": "claude-pro", "name": "Claude Pro"}, "sku": {"id": 12, "label": "1 month"},
                "qty": 1, "price": 2200, "total": 2200, "currency": "USD", "pay_method": "balance",
                "created_at": "2026-12-05T08:14:05+00:00", "paid_at": "2026-12-05T08:14:05+00:00",
                "delivered_at": "2026-12-05T08:14:05+00:00", "preorder_deadline": null, "revealed": false},
 "account": {"email": "ops@example.com", "currency": "USD", "balance": 47800, "credit_limit": 0, "available": 47800,
             "debt": {"amount": 0, "since": null, "due_at": null, "overdue": false}}}
```

Then read what was bought with `POST /shop/orders/{no}/reveal` (a **secret** or **trade** key; no body):

```json
{"no": "CD20261205123456", "items": ["XXXX-XXXX-XXXX"]}
```

One entry per item: an activation code, or the account details as text. Showing them counts as delivery, exactly like
"Show codes" on the website: after that there are no refunds for a change of mind. Errors: `404 not_for_sale` (no such
option on sale), `400 bad_quantity`, `402 insufficient_funds` (the balance alone is too low), `409 out_of_stock`,
`429 over_limit` (the product's daily limit for your account), `400 bad_pay_method` (this product cannot be paid from
the balance), `409 not_delivered` (reveal before delivery). `GET /shop/orders` pages like `GET /orders` and filters
by `reference` and `status`.

### Webhooks

Instead of polling, give us the address of your server and we POST each event to it as JSON:

```json
{"id": "evt_6f1c2a4e8b0d4d6e9a512b7f", "event_id": "evt_6f1c2a4e8b0d4d6e9a512b7f", "type": "ping", "created_at": "2026-12-03T08:14:09+00:00",
 "data": {"webhook_id": 7}}
```

| Event | When | `data` |
| --- | --- | --- |
| `order.paid` | An order or renewal is paid | `order` |
| `device.ready` | A machine is delivered (at once, or later for a pre-order) | `device` |
| `device.renewed` | A renewal moved the end date | `device` |
| `device.expiring` | 7, 3 and 1 days before the end | `device`, `days_left` |
| `device.expired` | The rental ended and remote locking was requested | `device` |
| `device.released` | The retention period ended and the machine was released for cleanup | `device` |
| `device.reset` | A reset finished; the passwords are new | `device` |
| `order.refunded` | Support refunded (part of) an order | `order` (with `refunded`), `refund` (`amount`, `to`) |
| `shop_order.delivered` | A shop order is delivered (at once, or later for a pre-order) | `shop_order` (read the items with `POST /shop/orders/{no}/reveal`) |
| `ping` | You pressed "send test" | `webhook_id` |

Device webhook payloads set `connection` to `null`. Use the `secret` or `trade` scope to retrieve credentials through `GET /devices/{device_id}`.

Add an endpoint with `POST /webhooks` and `{"url": "https://…", "events": ["device.ready", "device.expiring"]}`
(an empty or missing `events` means all). Unrecognised events return `400 webhook_bad_event`. The answer includes `secret` (`whsec_…`), **shown only once**. At most 5
endpoints per account; the URL must be `https://` on a public address (`400 webhook_https_only`,
`webhook_bad_url`, `webhook_private_address`, `webhook_unresolvable`, `webhook_limit`).

Every request carries `Macyun-Event`, `Macyun-Delivery` (the event id, the same on every retry: use it to ignore
duplicates) and `Macyun-Signature: t=<unix seconds>,v1=<hex>`. Check it before trusting the body: compute
HMAC-SHA256 with your secret over `<t>.<the raw request body>`, compare it with `v1` in constant time, and reject
requests whose `t` is more than 5 minutes old.

```python
import hashlib, hmac, re, time

def verify(secret: str, header: str, body: bytes) -> bool:
    match = re.fullmatch(r"t=([0-9]{1,12}),v1=([0-9a-f]{64})", header or "")
    if not secret or match is None:
        return False
    timestamp, received = match.groups()
    if abs(time.time() - int(timestamp)) > 300:
        return False
    signed = timestamp.encode("ascii") + b"." + body
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, received)
```

Answer with any 2xx within 10 seconds. Anything else is retried after 1 min, 5 min, 30 min, 2 h, 6 h, 12 h and 24 h;
events can arrive more than once and out of order, so look at `created_at` and the object's own state. An endpoint
that fails 50 deliveries in a row is switched off (`enabled: false`). To re-enable and send a new ping, call
`POST /webhooks/{hid}/test`. If support disabled the endpoint, this request returns `409 webhook_disabled`.
Contact support to restore delivery.

For a failed delivery, look up its `id` in `GET /webhooks/{hid}/deliveries` and pass it as `event_id` in
`POST /webhooks/{hid}/deliveries/{event_id}/replay`. No body is needed. The response is the `Delivery` object, now
`queued`, with `attempts: 0` and an incremented `replays` count. Replays keep the body and `Macyun-Delivery`
identifier and use a fresh signature timestamp. A delivery permits at most 3 replay rounds. An endpoint must be
enabled and belong to the key's account. The new payload field `event_id` identifies the business event across
subscriptions. Use `id` or `Macyun-Delivery` for delivery deduplication and `event_id` for cross-subscription
deduplication when present. Older queued bodies may omit `event_id`.

## Errors

Every error is `{"error": "code", "message": "text"}`, plus `"fields": [{"field": "...", "problem": "..."}]` when
specific fields are wrong. After a transport failure or 5xx on a purchase, check the outcome using the original purchase intent and key.

| HTTP | error | What happened | What your code should do |
| --- | --- | --- | --- |
| 400 | `bad_request` | Body or parameter missing or invalid, unknown field, invalid JSON | Fix the request using `fields` |
| 400 | `missing_idempotency_key` | No Idempotency-Key on a real machine purchase, renewal or shop purchase | Add one (rule 1) |
| 400 | `bad_idempotency_key` | Idempotency-Key too long or with other characters | Use a UUID |
| 400 | `missing_max_total` | A real purchase has no approved spend limit | Persist the approved amount in USD cents |
| 400 | `bad_reference` | `reference` has other characters or is too long | Fix it |
| 400 | `bad_sku` | Unknown sku | Take one from `GET /catalog` |
| 400 | `bad_model` `bad_chip` `bad_variant` `bad_memory` `bad_storage` | The spelled-out configuration does not exist | Use `sku` from `GET /catalog` |
| 400 | `bad_term` | months is not 1, 3, 6 or 12 | Fix it |
| 400 | `bad_ai` | Unknown AI provider or tier, or a provider twice | Take them from `GET /catalog` |
| 400 | `discount_invalid` `discount_expired` `discount_used_up` `discount_already_used` `discount_min_months` `discount_wrong_model` `discount_new_only` `discount_not_started` | The discount code cannot be used for this | Order without it, or fix it |
| 401 | `missing_key` | No `Authorization: Bearer …` header | Add it |
| 401 | `invalid_key` | The key does not exist or was revoked | Stop; a person must create a new key |
| 402 | `insufficient_funds` | Insufficient balance (shop) or balance plus credit line (machine) | Stop; a person must top up on the website |
| 402 | `account_overdue` | The debt is past due | Stop; a person must top up |
| 403 | `insufficient_scope` | The key lacks this operation's scope | Use the scope listed for this operation |
| 403 | `ip_not_allowed` | This IP is not on the key's allowlist | Call from an allowed server |
| 403 | `api_not_approved` `api_suspended` `account_disabled` | API access is not (or no longer) allowed | Stop; contact support |
| 404 | `not_found` | No such order, device or path on this account | Check the id / path |
| 405 | `method_not_allowed` | Wrong HTTP method for this path | Check the table of endpoints |
| 409 | `out_of_stock` | Nothing free for this configuration and `allow_preorder` is false | Rule 6 |
| 409 | `idempotency_conflict` | This Idempotency-Key was used for a different request | Use a new key for a new purchase |
| 409 | `price_changed` | The current total exceeds the approved spend limit | Quote again and obtain approval |
| 404 | `not_for_sale` | Shop: no such option on sale | Take `sku_id` from `GET /shop/products` |
| 400 | `bad_quantity` | Shop: `qty` is below 1 or above the option's `max_qty` | Fix it |
| 400 | `bad_pay_method` | Shop: this product cannot be paid from the balance | Buy it on the website |
| 429 | `over_limit` | Shop: over the product's daily limit for your account | Buy fewer, or wait until tomorrow |
| 409 | `not_delivered` | Shop: reveal before the order was delivered | Wait for `shop_order.delivered` |
| 409 | `cannot_renew` | The device is pending or released | Check `GET /devices/{device_id}` |
| 409 | `inactive` `locked` | Restart / reset: the device is not running, or remote access is closed | Renew first |
| 409 | `machine_offline` | Restart / reset: the Mac is not reachable now (we are notified automatically) | Wait; open a ticket if it lasts |
| 409 | `no_agent` `agent_old` | Restart / reset is not available on this Mac (yet) | Open a ticket, or retry in a few minutes |
| 409 | `job_running` | A restart, reset or set-up is still in progress | Wait until it finishes |
| 400 | `confirm_required` | Reset without `{"confirm": "erase"}` | Add it |
| 400 | `webhook_https_only` `webhook_bad_url` `webhook_private_address` `webhook_unresolvable` `webhook_limit` | The webhook URL cannot be used, or you have 5 already | Fix the URL / delete one |
| 400 | `webhook_bad_event` | An event name is unknown | Use the event vocabulary from GET /webhooks |
| 409 | `webhook_disabled` `webhook_delivery_not_failed` `webhook_replay_limit` | A delivery cannot be replayed in its current state | Enable the endpoint if needed and inspect the delivery state and replay count |
| 429 | `too_many_unpaid` | Too many unpaid website orders on the account | Stop; a person must pay or cancel them |
| 429 | `rate_limited` | Too many requests | Wait `Retry-After` seconds, retry the same request |
| 500 / 503 | `server_error` | The service failed or its rate-limit store is unavailable | Reconcile purchases using the original account, path and key. Follow `Retry-After` when supplied. |

## Complete client (Python 3.8+, standard library only)

Save as `macyun.py`, set the environment variable `MACYUN_KEY`, run `python3 macyun.py`. It lists what is in stock,
then checks the first matching machine using `dry_run`. This command needs the `order` scope. The `order` and `renew` functions accept a persistent key and an approved `max_total` for an actual purchase.

```python
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "{base}"
KEY = os.environ["MACYUN_KEY"]


class ApiError(Exception):
    def __init__(self, status, body):
        self.status, self.code = status, body.get("error", "unknown")
        self.fields = body.get("fields") or []
        super().__init__("%s %s: %s %s" % (status, self.code, body.get("message", ""), self.fields or ""))


def call(method, path, body=None, params=None, idempotency_key=None, tries=5):
    """One API call with safe retries: network errors, 429 and 5xx are retried with the SAME Idempotency-Key."""
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    headers = {"Authorization": "Bearer " + KEY, "Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    purchase = (path in ("/orders", "/shop/orders") or path.endswith("/renew")) and method == "POST"
    can_retry = method == "GET" or path == "/quote" or (purchase and (idempotency_key or (body and body.get("dry_run"))))
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read())
            except ValueError:
                err = {"error": "http_%d" % e.code}
            if can_retry and ((e.code == 429 and err.get("error") == "rate_limited") or e.code >= 500):
                time.sleep(int(e.headers.get("Retry-After") or 2 ** attempt))
                continue
            raise ApiError(e.code, err)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if not can_retry:
                raise
            time.sleep(2 ** attempt)           # the request may have arrived: retrying with the same key is safe
    raise RuntimeError("the API could not be reached after %d tries" % tries)


def in_stock(model=None):
    params = {"in_stock": "true"}
    if model:
        params["model"] = model
    return call("GET", "/catalog", params=params)["machines"]


def order(sku, months=1, reference=None, allow_preorder=False, ai=None, dry_run=True, max_total=None, key=None):
    body = {"sku": sku, "months": months, "allow_preorder": allow_preorder}
    if reference:
        body["reference"] = reference
    if ai:
        body["ai"] = ai
    if dry_run:
        body["dry_run"] = True
        return call("POST", "/orders", body)
    if max_total is None or not key:
        raise ValueError("Pass the approved limit and key from your persistent purchase record")
    body["max_total"] = max_total
    return call("POST", "/orders", body, idempotency_key=key)


def wait_until_delivered(order_no, every=300):
    while True:
        r = call("GET", "/orders/" + order_no)
        if r["order"]["status"] == "delivered":
            return r["device"]
        if r["order"]["status"] not in ("preorder",):
            raise RuntimeError("order %s is %s" % (order_no, r["order"]["status"]))
        time.sleep(every)


def renew(device_id, months, max_total, key):
    if max_total is None or not key:
        raise ValueError("Pass the approved limit and key from your persistent purchase record")
    return call("POST", "/devices/%d/renew" % device_id, {"months": months, "max_total": max_total},
                idempotency_key=key)


def all_orders(**filters):
    out, after = [], None
    while True:
        params = dict(filters, limit=100)
        if after:
            params["starting_after"] = after
        page = call("GET", "/orders", params=params)
        out += page["data"]
        if not page["has_more"]:
            return out
        after = page["data"][-1]["no"]


if __name__ == "__main__":
    acct = call("GET", "/account")
    print("available: US$%.2f" % (acct["available"] / 100))
    machines = in_stock("Mac mini")
    for m in machines:
        print("%-36s US$%.2f/month  free: %d" % (m["sku"], m["monthly"] / 100, m["in_stock"]))
    if not machines:
        sys.exit("nothing in stock right now")
    check = order(machines[0]["sku"], dry_run=True)
    print("would cost US$%.2f, balance after: US$%.2f" % (check["amounts"]["total"] / 100, check["balance_after"] / 100))
```

The same dry run with curl:

```bash
curl -sS -X POST {base}/orders \
  -H "Authorization: Bearer $MACYUN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"sku": "mac-mini_m4_10c10g_16gb_256gb", "months": 1, "dry_run": true}'
```

## Recipes

- **Order several machines:** one `POST /orders` per machine, each with its own Idempotency-Key and its own
  `reference` (for example `job-77-1`, `job-77-2`). Check `available` in `GET /account` first, or use `dry_run`.
- **Renew everything that ends within 7 days:** `GET /devices?status=active`, keep those whose `ends_at` is less than
  7 days away, `POST /devices/{device_id}/renew` for each (own Idempotency-Key each).
- **Find what you ordered for a customer:** `GET /orders?reference=customer-1042`.
- **Watch the balance:** `GET /account` before a batch; stop on `402 insufficient_funds` and ask a person to top up.
- **Hand a machine to your next customer:** `POST /devices/{device_id}/reset` with `{"confirm": "erase"}`, wait for the
  `device.reset` webhook, then read the new passwords with `GET /devices/{device_id}`.
- **React instead of polling:** subscribe to `device.ready`, `device.expiring` and `device.renewed`.

## Changelog

- 2026-12-05: the shop is in the API (`GET /shop/products`, `POST /shop/orders`, `GET /shop/orders`,
  `GET /shop/orders/{no}`, `POST /shop/orders/{no}/reveal`) with the `shop_order.delivered` webhook. Automatic outage
  compensation and its `device.compensated` webhook were removed.
- 2026-12-04: restart and reset a Mac (`POST /devices/{device_id}/reboot`, `POST /devices/{device_id}/reset`); webhooks
  (`/webhooks`) with signed deliveries and retries.
- 2026-12-03: `Idempotency-Key` is required on orders and renewals; unknown or misspelt fields are an error (400 with
  `fields`); new `reference` and `dry_run` fields; every error has the same `{"error", "message"}` shape; `amounts`
  has `ai_discount` (account discounts); a trailing slash on a path is accepted. Idempotency keys are kept for good:
  never reuse one for a different purchase.

## Prompt for an AI assistant

Copy this to your AI assistant together with this file:

> Using the macyun API guide above, write a program in <language> that <what you need, e.g. "orders one Mac mini M4
> for 1 month when I run it with a customer id, and prints the order number and status">. Read the API key from the
> environment variable MACYUN_KEY. Follow every rule in "Rules your code must follow", especially the Idempotency-Key
> rules. Test it with "dry_run": true first and show me the output before ordering for real.
