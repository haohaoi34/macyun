"""The operations screen, the to-do queue, the global search, the theme switch and the machine charts' data."""
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from .. import console, fleet, health, store
from ..config import settings
from ..db import get_db
from ..models import Device, Machine, MachineJob, MachineMetric, MachineMetricHourly, Order, User, now, spec_key
from .views import CST, THEME_COOKIE, _cash, _size, admin, back, form, render, require_area, role_of, router

SCENE_NAMES = {'overview': '运营总览', 'fleet': '机群', 'business': '经营'}


def _no_store(data):
    return JSONResponse(data, headers={'Cache-Control': 'no-store'})


@router.get('/', response_class=HTMLResponse)
def overview_page(request: Request, scene: str = 'overview', db: DB = Depends(get_db), me: User = Depends(admin)):
    scene = scene if scene in console.SCENES else 'overview'
    day0 = datetime.now(CST).replace(hour=0, minute=0, second=0, microsecond=0)
    return render(request, 'console.html', nav='home', scene=scene, scenes=SCENE_NAMES, data=console.screen(db, scene),
                  cash=_cash(db, day0), rate=store.rate(db))


@router.get('/screen', response_class=HTMLResponse)
def screen_page(request: Request, scene: str = 'overview', wall: int = 0, money: int = 1, rotate: int = 60,
                db: DB = Depends(get_db), me: User = Depends(admin)):
    """Full-window screen. wall=1: a 1920×1080 canvas scaled to the display, scenes taking turns every `rotate` seconds
    (0 keeps one), nothing to click. money=0 leaves every amount out (also of the data the page fetches)."""
    if role_of(me) == 'screen':
        wall = 1
    scene = scene if scene in console.SCENES else 'overview'
    rotate = 0 if rotate <= 0 else max(20, min(rotate, 600))
    return render(request, 'screen.html', scene=scene, scenes=SCENE_NAMES, wall=bool(wall), money=bool(money), rotate=rotate,
                  data=console.screen(db, scene, money=bool(money)))


@router.get('/api/screen')
def screen_data(scene: str = 'overview', money: int = 1, db: DB = Depends(get_db), me: User = Depends(admin)):
    return _no_store(console.screen(db, scene, money=bool(money)))


# ---------- to-do ----------

@router.get('/todo', response_class=HTMLResponse)
def todo_page(request: Request, db: DB = Depends(get_db), me: User = Depends(admin)):
    t = now()
    preorders = db.execute(select(Order).where(Order.status == 'preorder').order_by(Order.deadline_at)).scalars().all()
    expiring = db.execute(select(Device).where(Device.status == 'active', Device.ends_at < t + timedelta(days=7))
                          .order_by(Device.ends_at).limit(40)).scalars().all()
    ai_todo = [d for d in db.execute(select(Device).where(Device.status.in_(('active', 'pending')))).scalars().all()
               if any(a.get('status') != 'active' for a in d.ai or [])]
    rows = db.execute(select(Machine.model, Machine.chip, Machine.cpu, Machine.gpu, Machine.memory_gb, Machine.storage_gb,
                             Machine.status, func.count()).group_by(Machine.model, Machine.chip, Machine.cpu, Machine.gpu,
                                                                    Machine.memory_gb, Machine.storage_gb, Machine.status)).all()
    by_spec = {}
    for r in rows:
        k = spec_key(*r[:6])
        by_spec.setdefault(k, {'spec': '%s %s · %d/%d核 · %s · %s' % (r[0], r[1], r[2], r[3], _size(r[4]), _size(r[5]))})[r[6]] = r[7]
    return render(request, 'todo.html', nav='todo', items=console.todo(db, mask_emails=False), preorders=preorders, expiring=expiring,
                  ai_todo=ai_todo, stock=sorted(by_spec.values(), key=lambda x: x['spec']), backup=health.backup_state(db), dev=settings.dev_mode)


# ---------- search ----------

@router.get('/search', response_class=HTMLResponse)
def search_page(request: Request, q: str = '', db: DB = Depends(get_db), me: User = Depends(admin)):
    results = console.search(db, q)
    if len(results) == 1 and request.query_params.get('go') == '1':
        return RedirectResponse(results[0]['href'], status_code=303)
    return render(request, 'search.html', nav='', q=q.strip()[:120], results=results)


@router.get('/api/search')
def search_data(q: str = '', db: DB = Depends(get_db), me: User = Depends(admin)):
    return _no_store({'results': console.search(db, q)[:12]})


# ---------- theme ----------

@router.post('/theme')
async def set_theme(request: Request, me: User = Depends(admin)):
    f = await form(request)
    to = 'light' if f.get('theme') == 'light' else 'dark'
    nxt = f.get('back') or '/admin/'
    if not nxt.startswith('/admin') or '//' in nxt or '\\' in nxt:
        nxt = '/admin/'
    r = RedirectResponse(nxt, status_code=303)
    r.set_cookie(THEME_COOKIE, to, max_age=365 * 86400, httponly=True, secure=settings.cookie_secure, samesite='strict', path='/admin')
    return r


# ---------- one machine's charts ----------

RANGES = {'1h': (1, 60, 'raw'), '24h': (24, 300, 'raw'), '7d': (168, 3600, 'raw'), '30d': (720, 3600 * 3, 'hourly'), '90d': (2160, 3600 * 12, 'hourly')}


def _rows(db: DB, mid, since, step, source):
    if source == 'hourly':
        M = MachineMetricHourly
        epoch = func.extract('epoch', M.hour)
        b = (func.floor(epoch / step) * step).label('b')
        q = select(b, func.avg(M.cpu), func.max(M.cpu_max), func.avg(M.mem), func.max(M.disk), func.avg(M.gpu), func.avg(M.rx), func.avg(M.tx)) \
            .where(M.machine_id == mid, M.hour >= since)
    else:
        M = MachineMetric
        epoch = func.extract('epoch', M.at)
        b = (func.floor(epoch / step) * step).label('b')
        q = select(b, func.avg(M.cpu), func.max(M.cpu), func.avg(M.mem), func.max(M.disk), func.avg(M.gpu), func.avg(M.rx), func.avg(M.tx)) \
            .where(M.machine_id == mid, M.at >= since)
    r1 = lambda v: None if v is None else round(float(v), 1)
    ri = lambda v: None if v is None else int(v)
    return [[int(x[0]) * 1000, r1(x[1]), r1(x[2]), r1(x[3]), r1(x[4]), r1(x[5]), ri(x[6]), ri(x[7])]
            for x in db.execute(q.group_by(b).order_by(b)).all()]


@router.get('/api/machines/{mid:int}/metrics')
def machine_metrics(mid: int, range: str = '24h', db: DB = Depends(get_db), me: User = Depends(admin)):
    """Points [ms, cpu, cpu_max, mem, disk, gpu, rx, tx] for the machine page charts, plus what happened on the machine
    (jobs, and the gaps where it did not report) to mark on them."""
    require_area(me, 'fleet')
    m = db.get(Machine, mid)
    if not m:
        raise HTTPException(404, 'not_found')
    hours, step, source = RANGES.get(range, RANGES['24h'])
    t = now()
    since = t - timedelta(hours=hours)
    pts = _rows(db, mid, since, step, source)
    gaps, prev = [], None
    limit = max(step * 2, 300) * 1000
    for p in pts:
        if prev is not None and p[0] - prev > limit:
            gaps.append([prev, p[0]])
        prev = p[0]
    if prev is not None and (t.timestamp() * 1000 - prev) > limit and not fleet.online(m, fleet.offline_minutes(db)):
        gaps.append([prev, int(t.timestamp() * 1000)])
    jobs = db.execute(select(MachineJob).where(MachineJob.machine_id == mid, MachineJob.created_at >= since).order_by(MachineJob.id)).scalars().all()
    return _no_store({'range': range if range in RANGES else '24h', 'step': step, 'since': int(since.timestamp() * 1000), 'until': int(t.timestamp() * 1000),
                      'points': pts, 'gaps': gaps,
                      'jobs': [{'t': int((j.done_at or j.created_at).timestamp() * 1000), 'kind': console.JOB_NAMES.get(j.kind, j.kind),
                                'status': j.status, 'reason': console.REASONS.get(j.reason or '', '')} for j in jobs]})
