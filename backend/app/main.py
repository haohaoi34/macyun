"""macyun API and back office. Run: uvicorn app.main:app (one worker; see README)."""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse

from . import tasks
from .admin import card_views, console_views, fleet_views, mail_views, ops_views  # noqa: F401  (add their pages to the admin router before it is included)
from .admin.views import Hidden, NeedLogin, NeedTwoStep, ScreenOnly, router as admin_router
from .api.account import router as account_router
from .api.center import router as center_router
from .api.mailprefs import router as mailprefs_router
from .api.agent import router as agent_router
from .api.auth import router as auth_router
from .api.cards import router as cards_router
from .api.guest import router as guest_router
from .api.shop import router as shop_router
from .api.tickets import router as tickets_router
from .api.v1 import message as v1_message, router as v1_router, validation_fields
from .api.wallet import router as wallet_router
from .config import settings
from . import ratelimit
from .security import api_guard, client_ip
from .shop_pages import router as shop_pages_router

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')


@asynccontextmanager
async def lifespan(app):
    if settings.run_tasks:
        tasks.start()
    yield
    tasks.stop()


KEYED_API_PATHS = ('/api/pay/', '/api/v1/', '/api/agent/', '/api/mail/')
WRITE_METHODS = ('post', 'put', 'patch', 'delete')


class MacyunAPI(FastAPI):
    def openapi(self):
        if self.openapi_schema is not None:
            return self.openapi_schema
        spec = super().openapi()
        error = {'description': 'Invalid request', 'content': {'application/json': {'schema': {
            'type': 'object', 'required': ['error'], 'properties': {'error': {'type': 'string'}}}}}}
        for path, methods in spec['paths'].items():
            if not path.startswith('/api/') or path.startswith(KEYED_API_PATHS):
                continue
            for method, operation in methods.items():
                responses = operation['responses']
                if responses.pop('422', None) or method in WRITE_METHODS:
                    responses.setdefault('400', error)
                if method in WRITE_METHODS:
                    operation.setdefault('parameters', []).append({
                        'in': 'header', 'name': 'X-MB', 'required': True,
                        'schema': {'type': 'string', 'enum': ['1'], 'default': '1'},
                        'description': 'Required on website writes for CSRF protection.'})
        return spec


app = MacyunAPI(title='macyun', lifespan=lifespan, docs_url='/api/docs' if settings.dev_mode else None, redoc_url=None,
                openapi_url='/api/openapi.json' if settings.dev_mode else None,
                description='Website and operations API. [Reseller API v1 specification](/api/v1/openapi.json).',
                swagger_ui_oauth2_redirect_url=None, swagger_ui_parameters={'validatorUrl': None})


@app.middleware('http')
async def guard(request: Request, call_next):
    path = request.url.path
    if path.startswith('/api/v1/') and len(path) > 8 and path.endswith('/'):
        # API clients get the same answer with or without a trailing slash (no redirect a client might not follow)
        path = path.rstrip('/')
        request.scope['path'] = path
        request.scope['raw_path'] = path.encode()
    # The payment gateway posts to /api/pay/*, API clients authenticate /api/v1/* with a key and the Mac agents
    # /api/agent/* with a bearer token; none of them uses cookies. /api/mail/* are the email-settings links (signed, no
    # cookie, opened from a mail client). Everything else under /api needs the header.
    response = None
    if path.startswith('/api/') and not path.startswith(KEYED_API_PATHS):
        try:
            api_guard(request)
            # every website API call counts against the address, including the ones that need no sign-in
            # (stock, prices, config): 300 a minute is far above what a person clicking through the site makes
            if path != '/api/health':
                await run_in_threadpool(ratelimit.hit, 'api:ip:' + ratelimit.ip_key(client_ip(request)), 300, 60)
        except HTTPException as e:
            headers = {'Cache-Control': 'no-store', **(e.headers or {})}
            if e.status_code == 429:
                headers.setdefault('Retry-After', '30')
            response = JSONResponse({'error': e.detail}, status_code=e.status_code, headers=headers)
    if response is None:
        response = await call_next(request)
    h = response.headers
    h.setdefault('X-Content-Type-Options', 'nosniff')
    h.setdefault('X-Frame-Options', 'DENY')
    h.setdefault('Cross-Origin-Opener-Policy', 'same-origin')
    h.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=(), payment=(), usb=()')
    if path.startswith('/api/'):
        h.setdefault('Cache-Control', 'no-store')
        h.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        if path == '/api/docs' and settings.dev_mode:
            # FastAPI's Swagger page loads its bundle from jsDelivr and initializes it with an inline script.
            h.setdefault('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; "
                         "script-src https://cdn.jsdelivr.net 'unsafe-inline'; style-src https://cdn.jsdelivr.net 'unsafe-inline'; "
                         "connect-src 'self'; img-src 'self' data: https://fastapi.tiangolo.com")
        else:
            h.setdefault('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'")
    elif path.startswith('/admin/static/'):
        # pages link these with ?v=<content hash> (views.static_url), so a browser may keep them for a year
        h.setdefault('Cache-Control', 'public, max-age=31536000, immutable' if request.query_params.get('v') else 'no-cache')
        h.setdefault('Referrer-Policy', 'same-origin')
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


@app.exception_handler(ScreenOnly)
async def screen_only(request: Request, exc: ScreenOnly):
    return RedirectResponse('/admin/screen?wall=1', status_code=303)


@app.exception_handler(Hidden)
async def hidden(request: Request, exc: Hidden):
    return PlainTextResponse('Not Found', status_code=404)


ROUTER_ERRORS = {'Not Found': 'not_found', 'Method Not Allowed': 'method_not_allowed'}


def _error(request: Request, code, status, headers=None, fields=None):
    code = ROUTER_ERRORS.get(code, code) if isinstance(code, str) else 'bad_request'
    if request.url.path.startswith('/api/v1/'):
        code = 'rate_limited' if code == 'too_many' else code
        body = {'error': code, 'message': v1_message(code)}
        if fields:
            body['fields'] = fields
        return JSONResponse(body, status_code=status, headers=headers)
    return JSONResponse({'error': code}, status_code=status, headers=headers)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    """Every HTTP error, including unknown paths and wrong methods, in the same {"error": …} shape."""
    if not request.url.path.startswith('/api/') and exc.status_code in (404, 405) and not isinstance(exc, HTTPException):
        return PlainTextResponse('Not Found' if exc.status_code == 404 else 'Method Not Allowed', status_code=exc.status_code)
    return _error(request, exc.detail, exc.status_code, getattr(exc, 'headers', None), getattr(exc, 'fields', None))


@app.exception_handler(RequestValidationError)
async def bad_input(request: Request, exc: RequestValidationError):
    return _error(request, 'bad_request', 400, fields=validation_fields(exc.errors()) if request.url.path.startswith('/api/v1/') else None)


@app.exception_handler(Exception)
async def crashed(request: Request, exc: Exception):
    """Any unexpected error: a plain 500 for the client (no details), the traceback in the log, and a Telegram security
    message (at most one per kind of error every ten minutes)."""
    import traceback
    from . import notify
    logging.getLogger('macyun').exception('unhandled error on %s %s', request.method, request.url.path)
    where = traceback.extract_tb(exc.__traceback__)[-1] if exc.__traceback__ else None
    key = '%s:%s:%s' % (type(exc).__name__, where.filename if where else '', where.lineno if where else '')
    await run_in_threadpool(notify.security_once, 'crash:' + key, '<b>程序出错</b>\n%s %s\n%s\n位置：%s:%s' % (
        notify.e(request.method), notify.e(request.url.path[:120]), notify.e(type(exc).__name__),
        notify.e(os.path.basename(where.filename) if where else '?'), where.lineno if where else '?'))
    return _error(request, 'server_error', 500, headers={'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})


@app.get('/api/health')
def health():
    """For uptime monitors: 200 while the database answers and the background worker runs, else 503 (see monitor.py)."""
    from . import monitor
    ok, problem = monitor.healthy()
    if not ok:
        logging.getLogger('macyun.health').error('health check failed: %s', problem)
        return JSONResponse({'ok': False}, status_code=503, headers={'Cache-Control': 'no-store'})
    return {'ok': True}


app.include_router(account_router)
app.include_router(center_router)
app.include_router(mailprefs_router)
app.include_router(agent_router)
app.include_router(auth_router)
app.include_router(shop_router)
app.include_router(cards_router)
app.include_router(guest_router)
app.include_router(tickets_router)
app.include_router(wallet_router)
app.include_router(v1_router)
app.include_router(admin_router)
app.include_router(shop_pages_router)          # /<lang>/cards/ and /<lang>/cards/<slug>/ (before the dev site below)
app.mount('/admin/static', StaticFiles(directory=os.path.join(os.path.dirname(__file__), 'admin', 'static')), name='admin-static')

# Development convenience: serve the built website from the same origin (in production Caddy serves ../dist and
# the agent installers in deploy/agent-packages at /agent-files/).
if settings.dev_mode:
    if os.path.isdir(settings.agent_packages_dir):
        app.mount('/agent-files', StaticFiles(directory=settings.agent_packages_dir), name='agent-files')
    _dist = os.environ.get('STATIC_DIR') or os.path.join(os.path.dirname(__file__), '..', '..', 'dist')

    class _DevSite(StaticFiles):
        """The built website, except under /api/, where an unknown path is an API error like in production."""
        async def __call__(self, scope, receive, send):
            if scope['type'] == 'http' and scope['path'].startswith('/api/'):
                raise StarletteHTTPException(404, 'Not Found')
            await super().__call__(scope, receive, send)

    if os.path.isdir(_dist):
        app.mount('/', _DevSite(directory=_dist, html=True), name='site')
