"""macyun API and back office. Run: uvicorn app.main:app (one worker; see README)."""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse

from . import tasks
from .admin.views import Hidden, NeedLogin, NeedTwoStep, router as admin_router
from .api.auth import router as auth_router
from .api.shop import router as shop_router
from .api.tickets import router as tickets_router
from .config import settings
from .security import api_guard

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')


@asynccontextmanager
async def lifespan(app):
    if settings.run_tasks:
        tasks.start()
    yield
    tasks.stop()


app = FastAPI(title='macyun', lifespan=lifespan, docs_url='/api/docs' if settings.dev_mode else None, redoc_url=None,
              openapi_url='/api/openapi.json' if settings.dev_mode else None)


@app.middleware('http')
async def guard(request: Request, call_next):
    path = request.url.path
    # The payment gateway posts to /api/pay/* without our header; everything else under /api needs it.
    if path.startswith('/api/') and not path.startswith('/api/pay/'):
        try:
            api_guard(request)
        except HTTPException as e:
            return JSONResponse({'error': e.detail}, status_code=e.status_code)
    response = await call_next(request)
    h = response.headers
    h.setdefault('X-Content-Type-Options', 'nosniff')
    h.setdefault('X-Frame-Options', 'DENY')
    h.setdefault('Cross-Origin-Opener-Policy', 'same-origin')
    h.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=(), payment=(), usb=()')
    if path.startswith('/api/'):
        h.setdefault('Cache-Control', 'no-store')
        h.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        h.setdefault('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'")
    elif path.startswith('/admin'):
        h.setdefault('Cache-Control', 'no-store')
        h.setdefault('Referrer-Policy', 'same-origin')
        h.setdefault('X-Robots-Tag', 'noindex, nofollow')
        h.setdefault('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                                                "form-action 'self'; frame-ancestors 'none'; base-uri 'self'; object-src 'none'")
    return response


@app.exception_handler(NeedLogin)
async def need_login(request: Request, exc: NeedLogin):
    return RedirectResponse('/admin/login', status_code=303)


@app.exception_handler(NeedTwoStep)
async def need_two_step(request: Request, exc: NeedTwoStep):
    return RedirectResponse('/admin/security', status_code=303)


@app.exception_handler(Hidden)
async def hidden(request: Request, exc: Hidden):
    return PlainTextResponse('Not Found', status_code=404)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return JSONResponse({'error': exc.detail}, status_code=exc.status_code, headers=getattr(exc, 'headers', None))


@app.exception_handler(RequestValidationError)
async def bad_input(request: Request, exc: RequestValidationError):
    return JSONResponse({'error': 'bad_request'}, status_code=400)


@app.get('/api/health')
def health():
    return {'ok': True}


app.include_router(auth_router)
app.include_router(shop_router)
app.include_router(tickets_router)
app.include_router(admin_router)
app.mount('/admin/static', StaticFiles(directory=os.path.join(os.path.dirname(__file__), 'admin', 'static')), name='admin-static')

# Development convenience: serve the built website from the same origin (in production Caddy serves ../dist).
if settings.dev_mode:
    _dist = os.environ.get('STATIC_DIR') or os.path.join(os.path.dirname(__file__), '..', '..', 'dist')
    if os.path.isdir(_dist):
        app.mount('/', StaticFiles(directory=_dist, html=True), name='site')
