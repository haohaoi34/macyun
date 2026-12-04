"""Self-service in My Devices: restart or reset a rented Mac, receipts, billing details, and webhooks for resellers."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DB, object_session

from .. import fleet, ratelimit, receipts, sla, webhooks
from ..db import get_db
from ..models import AuditLog, Device, Invoice, MachineJob, User, Webhook, now
from ..security import check_password, require_user

router = APIRouter(prefix='/api')


# ---------- restart / reset ----------

def last_customer_job(db: DB, d: Device):
    if not d.machine_id:
        return None
    j = db.execute(select(MachineJob).where(MachineJob.machine_id == d.machine_id, MachineJob.reason == 'customer',
                                            MachineJob.created_at > now() - timedelta(days=1))
                   .order_by(MachineJob.id.desc()).limit(1)).scalar_one_or_none()
    return {'kind': j.kind, 'status': j.status, 'at': j.created_at.isoformat()} if j else None


def self_service(d: Device):
    """What the account page shows for restart / reset, and the compensations of this rental."""
    db = object_session(d)
    m = d.machine if d.status == 'active' else None
    out = {'reboot': fleet.customer_can(m, 'reboot') if m else 'inactive',
           'reset': fleet.customer_can(m, 'reset') if m else 'inactive',
           'online': bool(m and m.agent_token and fleet.online(m, fleet.offline_minutes(db))),
           'job': last_customer_job(db, d) if m else None}
    out['compensations'] = [{'hours': c.hours, 'minutes': c.minutes, 'kind': c.kind, 'at': c.created_at.isoformat(),
                             'from': c.outage_from.isoformat() if c.outage_from else None,
                             'to': c.outage_to.isoformat() if c.outage_to else None} for c in sla.recent(db, d)]
    return out


def start_job(db: DB, d: Device, kind, actor_id):
    """Queue a restart or reset the customer asked for. Raises HTTPException with a code the pages translate."""
    if d.status != 'active' or not d.machine:
        raise HTTPException(409, 'inactive')
    m = d.machine
    why = fleet.customer_can(m, kind)
    if why:
        raise HTTPException(409, why)
    if not fleet.online(m, fleet.offline_minutes(db)):
        raise HTTPException(409, 'machine_offline')
    busy = db.execute(select(MachineJob.id).where(MachineJob.machine_id == m.id, MachineJob.status.in_(('queued', 'sent')),
                                                  MachineJob.kind.in_(('reboot', 'reset', 'setup', 'lock', 'unlock')))).first()
    if busy:
        raise HTTPException(409, 'job_running')
    j = fleet.enqueue(db, m, kind, 'customer', actor_id)
    sla.maintenance_window(m, kind)
    db.add(AuditLog(actor_id=actor_id, action='customer_' + kind, target='device:%d' % d.id, detail='machine #%d' % m.id))
    return j


def my_device(db: DB, user: User, device_id):
    d = db.execute(select(Device).where(Device.id == device_id, Device.user_id == user.id).with_for_update()).scalar_one_or_none()
    if not d:
        raise HTTPException(404, 'not_found')
    return d


@router.post('/devices/{device_id}/reboot')
def reboot(device_id: int, user: User = Depends(require_user), db: DB = Depends(get_db)):
    d = my_device(db, user, device_id)
    ratelimit.hit('reboot:device:%d' % d.id, 5, 3600)
    start_job(db, d, 'reboot', user.id)
    db.commit()
    from .shop import device_json
    return device_json(d)


class ResetIn(BaseModel):
    password: str = Field(max_length=256)


@router.post('/devices/{device_id}/reset')
def reset(device_id: int, body: ResetIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Delete the customer account on the Mac with all its files and make a fresh one with new passwords. The customer
    confirms with their sign-in password, since it cannot be undone."""
    ratelimit.hit('pw:user:%d' % user.id, 10, 900)
    if not check_password(user.password_hash, body.password or ''):
        raise HTTPException(400, 'bad_password')
    d = my_device(db, user, device_id)
    ratelimit.hit('reset:device:%d' % d.id, 2, 86400)
    start_job(db, d, 'reset', user.id)
    db.commit()
    from .shop import device_json
    return device_json(d)


# ---------- receipts ----------

@router.get('/invoices')
def invoices(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Invoice).where(Invoice.user_id == user.id).order_by(Invoice.id.desc()).limit(500)).scalars().all()
    return {'invoices': [receipts.json_of(i) for i in rows]}


@router.get('/invoices/print', response_class=HTMLResponse)
def invoices_print(request: Request, lang: str = '', user: User = Depends(require_user), db: DB = Depends(get_db)):
    """Several of the customer's receipts in one page, to print or save as one PDF: /api/invoices/print?no=A&no=B."""
    nos = [n[:32] for n in request.query_params.getlist('no') if n][:50]
    rows = db.execute(select(Invoice).where(Invoice.no.in_(nos), Invoice.user_id == user.id).order_by(Invoice.id)).scalars().all() if nos else []
    if not rows:
        raise HTTPException(404, 'not_found')
    return HTMLResponse(receipts.render_many(rows, lang or user.lang), headers={'Content-Security-Policy': receipts.CSP, 'Cache-Control': 'private, no-store'})


@router.get('/invoices/{no}', response_class=HTMLResponse)
def invoice_page(no: str, lang: str = '', user: User = Depends(require_user), db: DB = Depends(get_db)):
    inv = db.execute(select(Invoice).where(Invoice.no == no[:32], Invoice.user_id == user.id)).scalar_one_or_none()
    if not inv:
        raise HTTPException(404, 'not_found')
    return HTMLResponse(receipts.render(inv, lang or user.lang), headers={'Content-Security-Policy': receipts.CSP, 'Cache-Control': 'private, no-store'})


# ---------- webhooks ----------

def _hook(db: DB, user: User, hid):
    w = db.execute(select(Webhook).where(Webhook.id == hid, Webhook.user_id == user.id)).scalar_one_or_none()
    if not w:
        raise HTTPException(404, 'not_found')
    return w


def _api_user(user: User):
    if user.api_access != 'approved':
        raise HTTPException(403, 'api_not_approved')


@router.get('/webhooks/{hid}/deliveries')
def hook_deliveries(hid: int, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """The latest 20 deliveries to one of the customer's webhook addresses, newest first."""
    return {'deliveries': webhooks.deliveries_of(db, _hook(db, user, hid))}


@router.get('/webhooks')
def list_hooks(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Webhook).where(Webhook.user_id == user.id).order_by(Webhook.id)).scalars().all()
    return {'webhooks': [dict(webhooks.json_of(w), deliveries=webhooks.deliveries_of(db, w, 5)) for w in rows],
            'events': list(webhooks.EVENTS), 'limit': webhooks.MAX_PER_USER}


class HookIn(BaseModel):
    url: str = Field(max_length=500)
    events: list[str] = Field(default_factory=list, max_length=20)
    password: str = Field(default='', max_length=256)


@router.post('/webhooks')
def add_hook(body: HookIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """A new endpoint. The signing secret is shown in this answer only."""
    _api_user(user)
    ratelimit.hit('webhook:user:%d' % user.id, 20, 3600)
    ratelimit.hit('pw:user:%d' % user.id, 10, 900)
    if not check_password(user.password_hash, body.password or ''):
        raise HTTPException(400, 'bad_password')
    try:
        w, secret = webhooks.create(db, user, body.url, body.events)
    except webhooks.WebhookError as e:
        raise HTTPException(400, str(e))
    db.commit()
    return dict(webhooks.json_of(w), secret=secret)


@router.post('/webhooks/{hid}/delete')
def delete_hook(hid: int, user: User = Depends(require_user), db: DB = Depends(get_db)):
    w = _hook(db, user, hid)
    db.add(AuditLog(actor_id=user.id, action='webhook_delete', target='webhook:%d' % w.id, detail=w.url[:200]))
    db.delete(w)
    db.commit()
    return {'ok': True}


@router.post('/webhooks/{hid}/enable')
def enable_hook(hid: int, user: User = Depends(require_user), db: DB = Depends(get_db)):
    _api_user(user)
    w = _hook(db, user, hid)
    w.enabled, w.disabled_reason, w.fails = True, None, 0
    db.commit()
    return webhooks.json_of(w)


@router.post('/webhooks/{hid}/test')
def test_hook(hid: int, user: User = Depends(require_user), db: DB = Depends(get_db)):
    _api_user(user)
    ratelimit.hit('webhook-test:user:%d' % user.id, 10, 600)
    w = _hook(db, user, hid)
    eid = webhooks.test(db, w)
    db.commit()
    from .. import mailer
    mailer.kick()                     # wakes the background worker, which also sends webhooks
    return {'ok': True, 'event_id': eid}


@router.post('/webhooks/{hid}/deliveries/{event_id}/replay')
def replay_hook_delivery(hid: int, event_id: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    _api_user(user)
    ratelimit.hit('webhook-replay:user:%d' % user.id, 10, 600)
    try:
        result = webhooks.replay(db, user.id, hid, event_id)
    except webhooks.WebhookError as error:
        raise HTTPException(404 if str(error) == 'not_found' else 409, str(error)) from error
    db.commit()
    return result
