"""
main.py
=======
八卦推演 — FastAPI application entry point.

Run with:
    uvicorn main:app --host 127.0.0.1 --port 8888 --reload
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from config import settings
from api.bazi          import router as bazi_router
from api.liuyao        import router as liuyao_router
from api.qimen         import router as qimen_router
from api.fengshui      import router as fengshui_router
from api.date_selection import router as date_router
from api.knowledge     import router as knowledge_router
from api.agent         import router as agent_router
from api.models        import router as models_router
from api.ziwei         import router as ziwei_router
from api.narration     import router as narration_router
from api.auth          import router as auth_router
from api.admin         import router as admin_router
from api.localization  import router as localization_router

# ─────────────────────────────────────────────────────────────
# App
# ─────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(_app):
    from knowledge.corpus.public_seed import ensure_public_corpus
    ensure_public_corpus()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="八卦推演 API",
    description=(
        "中国传统命理系统后端 API\n\n"
        "涵盖：八字 | 六爻 | 奇门遁甲 | 风水 | 择日 | 知识库"
    ),
    version="2.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─────────────────────────────────────────────────────────────
# CORS
# ─────────────────────────────────────────────────────────────

# The browser client is local by default.  LAN/public deployments must opt in
# to their exact origins through CORS_ORIGINS; a wildcard is never accepted.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Content-Type", "X-User-Token", "X-Admin-Token",
        "X-Locale", "X-Translation-Enabled", "X-Show-Original-Classics",
        "X-LLM-Key", "X-LLM-Provider", "X-LLM-Base-Url",
        "X-LLM-Model", "X-LLM-Style",
    ],
)

_PUBLIC_API_PATHS = {
    "/api/v1/user/register",
    "/api/v1/user/login",
    "/api/v1/i18n/locales",
    "/api/v1/i18n/detect",
}


@app.middleware("http")
async def require_authenticated_api(request: Request, call_next):
    """Require a valid user session for every non-public application API."""
    path = request.url.path.rstrip("/") or "/"
    protected = (
        settings.auth_required
        and request.method != "OPTIONS"
        and path.startswith("/api/v1/")
        and path not in _PUBLIC_API_PATHS
        and not path.startswith("/api/v1/admin/")
    )
    if protected:
        from core.user_db import get_user_by_token

        token = request.headers.get("X-User-Token", "").strip()
        if not token or not get_user_by_token(token):
            return JSONResponse(
                status_code=401,
                content={
                    "success": False, "message": "请先登录", "detail": "请先登录",
                    "data": None, "errors": ["请先登录"],
                },
                headers={"Cache-Control": "no-store"},
            )
    response = await call_next(request)
    # Custom session headers are not HTTP Authorization; shared caches must
    # never reuse account/model/locale responses across clients.
    if path.startswith('/api/v1/'):
        cache_policy = response.headers.get('Cache-Control', '')
        directives = {part.strip().split('=', 1)[0].lower() for part in cache_policy.split(',')}
        if 'no-store' not in directives:
            response.headers['Cache-Control'] = (cache_policy + ', ' if cache_policy else '') + 'no-store'
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    return response

# ─────────────────────────────────────────────────────────────
# Routers
# ─────────────────────────────────────────────────────────────

app.include_router(bazi_router,       prefix="/api/v1")
app.include_router(liuyao_router,     prefix="/api/v1")
app.include_router(qimen_router,      prefix="/api/v1")
app.include_router(fengshui_router,   prefix="/api/v1")
app.include_router(date_router,       prefix="/api/v1")
app.include_router(knowledge_router,  prefix="/api/v1")
app.include_router(agent_router,      prefix="/api/v1")
app.include_router(models_router,     prefix="/api/v1")
app.include_router(ziwei_router,      prefix="/api/v1")
app.include_router(auth_router,       prefix="/api/v1")
app.include_router(narration_router,  prefix="/api/v1")
app.include_router(admin_router,       prefix="/api/v1", include_in_schema=False)
app.include_router(localization_router, prefix="/api/v1")

# The operations console is hosted by the backend and intentionally has no
# link, route, import or build dependency in the public React application.
_ADMIN_CONSOLE_DIR = Path(__file__).resolve().parent / "admin_console"
app.mount("/admin-assets", StaticFiles(directory=_ADMIN_CONSOLE_DIR), name="admin-assets")


@app.get("/admin", include_in_schema=False)
@app.get("/admin/", include_in_schema=False)
async def admin_console():
    return FileResponse(
        _ADMIN_CONSOLE_DIR / "index.html",
        headers={
            "Cache-Control": "no-store",
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'",
        },
    )

# ─────────────────────────────────────────────────────────────
# Root + health check
# ─────────────────────────────────────────────────────────────

@app.get("/", tags=["系统"])
async def root():
    from core.consultation.modules import public_modules
    return {
        "name":    "八卦推演 API",
        "version": app.version,
        "status":  "running",
        "docs":    "/docs",
        "modules": [module['name'] for module in public_modules()],
    }


@app.get("/health", tags=["系统"])
async def health():
    from core.consultation.modules import public_modules
    return {
        "success": True,
        "data": {
            "status": "ok",
            "version": app.version,
            "modules": [module['id'] for module in public_modules()],
            "port": settings.app_port,
        },
        "message": "运行正常",
    }


# ─────────────────────────────────────────────────────────────
# Global error handler
# ─────────────────────────────────────────────────────────────

def _error_message(detail, fallback: str) -> str:
    if isinstance(detail, str) and detail.strip():
        return detail.strip()
    if isinstance(detail, list):
        messages = [str(item.get("msg", "")) if isinstance(item, dict) else str(item) for item in detail]
        joined = "；".join(item for item in messages if item)
        if joined:
            return joined
    return fallback


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    message = _error_message(exc.detail, "请求失败")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": message,
            "detail": jsonable_encoder(exc.detail),
            "data": None,
            "errors": [message],
        },
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    details = jsonable_encoder(exc.errors())
    message = _error_message(details, "输入参数校验失败")
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": message,
            "detail": details,
            "data": None,
            "errors": [message],
        },
    )

@app.exception_handler(Exception)
async def global_error_handler(request, exc):
    logging.getLogger("bagua.api").exception(
        "Unhandled API error on %s %s", request.method, request.url.path, exc_info=exc
    )
    return JSONResponse(
        status_code=500,
        content={
            "success": False, "message": "服务内部错误", "detail": "服务内部错误",
            "data": None, "errors": ["服务内部错误"],
        },
    )


# ─────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
    )
