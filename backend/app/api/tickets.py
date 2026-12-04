"""Support tickets: a customer reports a problem, usually about one rented device, and follows the replies in My Devices."""
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from .. import mailer, notify, ratelimit
from ..db import get_db
from ..models import Device, Ticket, TicketMessage, User, now
from ..security import require_user

router = APIRouter(prefix='/api')

CATEGORIES = ('connect', 'network', 'hardware', 'ai', 'billing', 'other')
MAX_OPEN = 20           # open or answered tickets one customer may have at a time
MIN_LEN, MAX_LEN = 5, 4000


def iso(dt):
    return dt.isoformat() if dt else None


def unread(t: Ticket):
    """A reply from our staff that the customer has not opened yet."""
    return any(m.staff and (not t.user_seen_at or m.created_at > t.user_seen_at) for m in t.messages)


def ticket_json(t: Ticket):
    d = t.device
    return {'no': t.no, 'status': t.status, 'category': t.category, 'created_at': iso(t.created_at), 'updated_at': iso(t.updated_at),
            'unread': unread(t),
            'device': {'id': d.id, 'model': d.model, 'chip': d.chip, 'memory_gb': d.memory_gb, 'storage_gb': d.storage_gb} if d else None,
            'messages': [{'staff': m.staff, 'body': m.body, 'at': iso(m.created_at)} for m in t.messages]}


def clean_body(text):
    body = (text or '').replace('\r\n', '\n').strip()
    if len(body) < MIN_LEN:
        raise HTTPException(400, 'ticket_short')
    return body[:MAX_LEN]


def new_ticket_no(db: DB):
    for _ in range(20):
        no = 'T%s%06d' % (now().strftime('%Y%m%d'), secrets.randbelow(1000000))
        if not db.execute(select(Ticket.id).where(Ticket.no == no)).first():
            return no
    raise HTTPException(500, 'try_again')


def mine(db: DB, user: User, no: str, lock=False):
    stmt = select(Ticket).where(Ticket.no == no, Ticket.user_id == user.id)
    t = db.execute(stmt.with_for_update() if lock else stmt).scalar_one_or_none()
    if not t:
        raise HTTPException(404, 'not_found')
    return t


@router.get('/tickets')
def list_tickets(user: User = Depends(require_user), db: DB = Depends(get_db)):
    rows = db.execute(select(Ticket).where(Ticket.user_id == user.id).order_by(Ticket.updated_at.desc()).limit(50)).scalars().all()
    return {'tickets': [ticket_json(t) for t in rows]}


class TicketIn(BaseModel):
    category: str
    body: str
    device_id: int | None = None
    lang: str = 'en'


@router.post('/tickets')
def open_ticket(data: TicketIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('ticket:user:%d' % user.id, 5, 3600)
    ratelimit.hit('ticket:user-day:%d' % user.id, 15, 86400)
    if data.category not in CATEGORIES:
        raise HTTPException(400, 'bad_request')
    body = clean_body(data.body)
    device = None
    if data.device_id is not None:
        device = db.execute(select(Device).where(Device.id == data.device_id, Device.user_id == user.id)).scalar_one_or_none()
        if not device:
            raise HTTPException(404, 'not_found')
    still_open = db.execute(select(func.count()).select_from(Ticket)
                            .where(Ticket.user_id == user.id, Ticket.status != 'closed')).scalar_one()
    if still_open >= MAX_OPEN:
        raise HTTPException(409, 'too_many_tickets')
    t = Ticket(no=new_ticket_no(db), user_id=user.id, device_id=device.id if device else None, category=data.category,
               status='open', lang=mailer.lang_of(data.lang))
    t.messages.append(TicketMessage(staff=False, author_id=user.id, body=body))
    db.add(t)
    db.flush()
    mailer.notify_admin_ticket(t, body, new=True)
    mailer.send_ticket_opened(t)
    notify.ticket(t, body, True)
    db.commit()
    mailer.kick()
    db.refresh(t)
    return {'ticket': ticket_json(t)}


class ReplyIn(BaseModel):
    body: str


@router.post('/tickets/{no}/reply')
def reply(no: str, data: ReplyIn, user: User = Depends(require_user), db: DB = Depends(get_db)):
    ratelimit.hit('ticket-reply:user:%d' % user.id, 30, 3600)
    body = clean_body(data.body)
    t = mine(db, user, no, lock=True)
    t.messages.append(TicketMessage(staff=False, author_id=user.id, body=body))
    t.status = 'open'           # a reply to a closed ticket opens it again
    t.updated_at = now()
    t.user_seen_at = now()      # whoever answers has read the thread
    mailer.notify_admin_ticket(t, body, new=False)
    notify.ticket(t, body, False)
    db.commit()
    mailer.kick()
    db.refresh(t)
    return {'ticket': ticket_json(t)}


@router.post('/tickets/{no}/seen')
def seen(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    """The customer opened the conversation: our replies so far are read."""
    t = mine(db, user, no)
    t.user_seen_at = now()
    db.commit()
    return {'ok': True}


@router.post('/tickets/{no}/close')
def close(no: str, user: User = Depends(require_user), db: DB = Depends(get_db)):
    t = mine(db, user, no, lock=True)
    if t.status != 'closed':
        t.status = 'closed'
        t.updated_at = now()
        db.commit()
    db.refresh(t)
    return {'ticket': ticket_json(t)}
