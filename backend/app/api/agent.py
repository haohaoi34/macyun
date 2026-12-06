"""Endpoints for the macyun agent on the Macs (app/agent/agent.sh). Plain text in both directions so the agent
can stay a shell script: requests are form-encoded, answers are lines of space-separated words (base64 where a
value could contain spaces). Authentication: the enrolment key once, then a per-machine bearer token.
These paths are exempt from the X-MB header check in main.py: no browser cookie is involved."""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session as DB

from .. import fleet, mailer, notify, ratelimit
from ..config import settings
from ..db import get_db
from ..security import client_ip

router = APIRouter(prefix='/api/agent')


def text(lines, status=200, headers=None):
    return PlainTextResponse('\n'.join(lines) + '\n', status_code=status, headers={'Cache-Control': 'no-store', **(headers or {})})


async def fields(request: Request):
    f = await request.form()
    return {k: v for k, v in f.items() if isinstance(v, str)}


def authed(db, request: Request):
    """The Mac this bearer token belongs to. Wrong tokens are counted per address and refused after 60 an hour."""
    m = fleet.machine_for_token(db, bearer(request))
    if m:
        return m
    ratelimit.hit('agent-badtoken:' + ratelimit.ip_key(client_ip(request)), 60, 3600)
    return None


def bearer(request: Request):
    h = request.headers.get('authorization') or ''
    return h[7:].strip() if h.lower().startswith('bearer ') else ''


@router.get('/install.sh')
def install_sh():
    if not settings.dev_mode:
        raise HTTPException(404)
    return PlainTextResponse(fleet.install_script(), media_type='text/x-shellscript', headers={'Cache-Control': 'no-store'})


@router.get('/agent.sh')
def agent_sh():
    if not settings.dev_mode:
        raise HTTPException(404)
    body, version, sha = fleet.agent_script()
    return PlainTextResponse(body, media_type='text/x-shellscript',
                             headers={'Cache-Control': 'no-store', 'X-Agent-Version': version, 'X-Agent-Sha256': sha})


@router.post('/register')
async def register(request: Request, db: DB = Depends(get_db)):
    ip = client_ip(request)
    try:
        ratelimit.hit('agent-register:' + ratelimit.ip_key(ip), 30, 3600)
    except HTTPException as error:
        return text(['error ' + error.detail], error.status_code, error.headers)
    f = await fields(request)
    if not fleet.authorize_enrollment(db, f):
        try:
            ratelimit.hit('agent-badkey:' + ratelimit.ip_key(ip), 10, 3600)
        except HTTPException as error:
            return text(['error ' + error.detail], error.status_code, error.headers)
        return text(['error bad_key'], 403)
    try:
        m, token = fleet.register(db, f, ip)
    except ValueError as e:
        db.rollback()
        if str(e) == 'already_registered':
            notify.security_once('agent-rereg:' + (f.get('serial') or '')[:32],
                                 '<b>已登记的 Mac 想重新登记，已拒绝</b>\n序列号：%s\n来源 IP：%s\n如果是你们在重装，请先在后台机器页面「解除代理绑定」。'
                                 % (notify.e((f.get('serial') or '')[:32]), notify.e(ip)))
            return text(['error already_registered'], 409)
        return text(['error %s' % e], 400)
    db.commit()
    mailer.kick()
    return text(['ok', 'machine %d' % m.id, 'token %s' % token, 'label %s' % fleet.b64(m.label)])


@router.post('/heartbeat')
async def heartbeat(request: Request, db: DB = Depends(get_db)):
    try:
        m = authed(db, request)
    except HTTPException as error:
        return text(['error ' + error.detail], error.status_code, error.headers)
    if not m:
        return text(['error unauthorized'], 401)
    lines = fleet.heartbeat(db, m, await fields(request), client_ip(request))
    db.commit()
    mailer.kick()
    return text(lines)


@router.post('/result')
async def result(request: Request, db: DB = Depends(get_db)):
    try:
        m = authed(db, request)
    except HTTPException as error:
        return text(['error ' + error.detail], error.status_code, error.headers)
    if not m:
        return text(['error unauthorized'], 401)
    answer = fleet.result(db, m, await fields(request))
    db.commit()
    mailer.kick()
    return text([answer], 200 if answer == 'ok' else 409)
