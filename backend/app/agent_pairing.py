"""Owner approval and short-lived credentials for the standalone Mac installer."""
import re
from datetime import timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DB

from . import fleet, ratelimit
from .models import AgentPairing, Machine, now
from .security import seal, unseal

PAIR_TOKEN = re.compile(r'mp_[A-Za-z0-9_-]{43}')
PAIR_CODE = re.compile(r'[A-F0-9]{8}')
SERIAL = re.compile(r'[A-Z0-9]{6,32}')
PENDING_TTL = timedelta(hours=6)
HANDOFF_TTL = timedelta(minutes=15)
RETENTION = timedelta(days=2)
MAX_PENDING = 256
CAPACITY_LOCK = 724002
FIELD_LIMITS = {'hw': 8192, 'gpu_cores': 128, 'disk_bytes': 18, 'mem_bytes': 18,
                'hostname': 80, 'os': 40, 'v': 32, 'setup_done': 18}


class PairingError(ValueError):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.status = status


def _request_fields(fields):
    meta = {key: fields.get(key, '') for key in FIELD_LIMITS}
    if any(len(value) > FIELD_LIMITS[key] or '\x00' in value for key, value in meta.items()):
        raise PairingError('bad_metadata')
    for key in ('disk_bytes', 'mem_bytes', 'setup_done'):
        if meta[key] and not re.fullmatch(r'[0-9]+', meta[key]):
            raise PairingError('bad_metadata')
    try:
        hw = fleet.parse_hw(meta['hw'], meta['gpu_cores'], meta['disk_bytes'], meta['mem_bytes'])
    except (ValueError, OverflowError):
        raise PairingError('bad_metadata') from None
    if any(len(hw[key] or '') > 32 for key in ('model', 'chip', 'hw_model')):
        raise PairingError('bad_metadata')
    if any(not 0 <= (hw[key] or 0) <= 16384 for key in ('cpu', 'gpu', 'memory_gb')):
        raise PairingError('bad_metadata')
    return meta, (hw['serial'] or '').upper()


def poll(db: DB, token, fields, ip):
    """Return the pending state or the original credentials after owner approval."""
    if not PAIR_TOKEN.fullmatch(token):
        raise PairingError('bad_token', 401)
    digest = fleet.digest(token)
    lookup = select(AgentPairing).where(AgentPairing.token_hash == digest).with_for_update()
    row = db.scalar(lookup)
    if row is None:
        code = fields.get('code', '')
        serial = fields.get('serial', '').strip().upper()
        if not PAIR_CODE.fullmatch(code) or not SERIAL.fullmatch(serial):
            raise PairingError('bad_metadata')
        meta, hw_serial = _request_fields(fields)
        if hw_serial and serial != hw_serial:
            raise PairingError('bad_metadata')
        ratelimit.hit('agent-pair-new:' + ratelimit.ip_key(ip), 20, 3600)
        # Serialize new requests around the capacity check, and check again for retries of the same token.
        db.execute(select(func.pg_advisory_xact_lock(CAPACITY_LOCK)))
        row = db.scalar(lookup)
        if row is None:
            if db.scalar(select(func.count()).select_from(AgentPairing).where(
                    AgentPairing.status == 'pending', AgentPairing.expires_at > now())) >= MAX_PENDING:
                raise PairingError('queue_full', 503)
            row = AgentPairing(token_hash=digest, code=code, serial=serial, hostname=meta['hostname'], ip=ip,
                               metadata_fields=meta, expires_at=now() + PENDING_TTL)
            db.add(row)
            return None
    if (('serial' in fields and fields['serial'].strip().upper() != row.serial)
            or ('code' in fields and fields['code'] != row.code)):
        raise PairingError('request_mismatch', 409)
    if row.status in ('rejected', 'complete'):
        raise PairingError('rejected' if row.status == 'rejected' else 'completed', 410)
    if row.expires_at <= now() or row.status == 'expired':
        raise PairingError('expired', 410)
    if row.status == 'pending':
        return None
    if row.status != 'approved':
        raise PairingError('expired', 410)
    machine = db.get(Machine, row.machine_id) if row.machine_id else None
    credentials = unseal(row.sealed_token)
    if not machine or not credentials or machine.agent_token != fleet.digest(credentials):
        raise PairingError('expired', 410)
    return machine, credentials


def pending(db: DB):
    return db.scalars(select(AgentPairing).where(AgentPairing.status == 'pending', AgentPairing.expires_at > now())
                      .order_by(AgentPairing.id.desc()).limit(MAX_PENDING)).all()


def _pending_row(db: DB, request_id, code):
    row = db.get(AgentPairing, request_id, with_for_update=True, populate_existing=True)
    if row is None or row.status != 'pending' or row.expires_at <= now():
        raise PairingError('request_inactive', 409)
    if row.code != code:
        raise PairingError('bad_code')
    return row


def approve(db: DB, request_id, code):
    row = _pending_row(db, request_id, code)
    matches = db.scalars(select(Machine).where(func.upper(Machine.serial) == row.serial).with_for_update()).all()
    if len(matches) > 1 or any(machine.agent_token or machine.status == 'rented' for machine in matches):
        raise PairingError('already_registered', 409)
    fields = {**row.metadata_fields, 'serial': matches[0].serial if matches else row.serial}
    try:
        with db.begin_nested():
            machine, token = fleet.register(db, fields, row.ip, approved_pair=True)
    except IntegrityError:
        # Another enrollment path may have inserted this serial during the transaction.
        raise PairingError('already_registered', 409) from None
    row.status = 'approved'
    row.machine_id = machine.id
    row.sealed_token = seal(token)
    row.metadata_fields = {}
    row.expires_at = now() + HANDOFF_TTL
    return machine


def reject(db: DB, request_id, code):
    row = _pending_row(db, request_id, code)
    row.status = 'rejected'
    row.metadata_fields = {}


def acknowledge(db: DB, machine_id):
    """An authenticated heartbeat proves the installer saved its long-lived credentials."""
    db.execute(update(AgentPairing).where(AgentPairing.machine_id == machine_id, AgentPairing.status == 'approved')
               .values(status='complete', sealed_token=None))


def cleanup(db: DB, at):
    db.execute(delete(AgentPairing).where(AgentPairing.created_at < at - RETENTION))
    db.execute(update(AgentPairing).where(AgentPairing.status.in_(('pending', 'approved')), AgentPairing.expires_at <= at)
               .values(status='expired', sealed_token=None, metadata_fields={}))
