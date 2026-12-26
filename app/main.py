import time
import uuid
from collections import defaultdict, deque

import structlog
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.services.supabase import get_supabase

settings = get_settings()
configure_logging(settings.log_level)
log = structlog.get_logger()
app = FastAPI(title=settings.app_name, version="1.0.0", debug=settings.debug,
              description="SchemeSaathi public scheme discovery and citizen assistance APIs")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type", "X-Request-ID"])
app.include_router(router, prefix=settings.api_prefix)

_hits: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    request.state.request_id = request_id
    started = time.monotonic()
    if settings.rate_limit_enabled:
        key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        bucket = _hits[key]
        while bucket and now - bucket[0] > 60:
            bucket.popleft()
        if len(bucket) >= 120:
            return JSONResponse(status_code=429, content={"success": False, "message": "Rate limit exceeded",
                                  "error": {"code": "RATE_LIMITED", "details": []}, "meta": {"request_id": request_id}})
        bucket.append(now)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    log.info("http_request", method=request.method, path=request.url.path, status=response.status_code,
             duration_ms=round((time.monotonic() - started) * 1000), request_id=request_id)
    return response


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"code": "HTTP_ERROR", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={"success": False,
                          "message": detail.get("message", "Request failed"),
                          "error": {"code": detail.get("code", "HTTP_ERROR"), "details": detail.get("details", [])},
                          "meta": {"request_id": getattr(request.state, "request_id", str(uuid.uuid4()))}})


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"success": False, "message": "Request validation failed",
                          "error": {"code": "VALIDATION_ERROR", "details": details},
                          "meta": {"request_id": getattr(request.state, "request_id", str(uuid.uuid4()))}})


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    log.exception("unhandled_error", request_id=getattr(request.state, "request_id", ""), error_type=type(exc).__name__)
    return JSONResponse(status_code=500, content={"success": False, "message": "An unexpected error occurred",
                          "error": {"code": "INTERNAL_ERROR", "details": []},
                          "meta": {"request_id": getattr(request.state, "request_id", str(uuid.uuid4()))}})


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name, "environment": settings.app_env}


@app.get("/health/ready")
def ready():
    return {"status": "ready", "app": settings.app_name, "supabase_configured": get_supabase() is not None,
            "local_csv_available": True, "optional_services": {"groq": bool(settings.groq_api_key),
            "gemini": bool(settings.gemini_api_key), "ollama": bool(settings.ollama_model)}}
