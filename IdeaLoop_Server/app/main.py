"""FastAPI application entrypoint, middleware, health probes, and API router mounting."""

from contextlib import asynccontextmanager
import time
from uuid import uuid4

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.dependencies import SlidingWindowRateLimiter, get_client_ip
from app.core.exceptions import RateLimitExceededError, register_exception_handlers
from app.core.logging import configure_logging, get_logger, request_id_ctx
from app.database.session import check_database_health, engine
from app.schemas.common import HealthResponse, ReadinessResponse

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging(debug=settings.DEBUG)
    logger.info(
        "IdeaLoop AI backend starting",
        extra={
            "extra_fields": {
                "app_name": settings.APP_NAME,
                "environment": settings.APP_ENV,
                "google_oauth_configured": settings.is_google_oauth_configured,
                "microsoft_oauth_configured": settings.is_microsoft_oauth_configured,
                "openai_configured": settings.is_openai_configured,
            }
        },
    )
    yield
    await engine.dispose()
    logger.info("IdeaLoop AI backend shut down cleanly")


_enable_docs = settings.DEBUG and settings.APP_ENV != "production"
_global_rate_limiter = SlidingWindowRateLimiter(
    max_requests=settings.RATE_LIMIT_GLOBAL_PER_MINUTE,
    window_seconds=60,
)

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "InnovateX 2026 - IdeaLoop AI: Enterprise Employee Innovation Management Platform "
        "with OAuth 2.0 (Google & Microsoft), AI Evaluation, Semantic Duplicate Detection, "
        "Improvement Suggestions, Approval Workflows, Implementation Tracking, and Business Impact Analytics."
    ),
    docs_url="/docs" if _enable_docs else None,
    redoc_url="/redoc" if _enable_docs else None,
    openapi_url="/openapi.json" if _enable_docs else None,
    lifespan=lifespan,
)

# CORS Allowlist
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.middleware("http")
async def request_size_limit_middleware(request: Request, call_next) -> Response:
    content_length = request.headers.get("Content-Length")
    if content_length is not None:
        try:
            if int(content_length) > settings.MAX_REQUEST_SIZE_BYTES:
                return JSONResponse(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    content={
                        "success": False,
                        "message": f"Request payload exceeds maximum allowed size of {settings.MAX_REQUEST_SIZE_BYTES} bytes.",
                        "errors": [],
                        "error_code": "PAYLOAD_TOO_LARGE",
                    },
                )
        except ValueError:
            pass
    return await call_next(request)


@app.middleware("http")
async def request_context_and_security_headers_middleware(
    request: Request, call_next
) -> Response:
    req_id = request.headers.get("X-Request-ID") or str(uuid4())
    token = request_id_ctx.set(req_id)
    start = time.perf_counter()

    if request.url.path.startswith(settings.API_V1_PREFIX):
        try:
            _global_rate_limiter.check(f"global:{get_client_ip(request)}")
        except RateLimitExceededError as exc:
            request_id_ctx.reset(token)
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "success": False,
                    "message": exc.message,
                    "errors": [],
                    "error_code": exc.error_code,
                },
            )

    try:
        response: Response = await call_next(request)
    finally:
        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        logger.info(
            "HTTP request processed",
            extra={
                "extra_fields": {
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": duration_ms,
                }
            },
        )
        request_id_ctx.reset(token)

    response.headers["X-Request-ID"] = req_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    if request.url.path.startswith(settings.API_V1_PREFIX):
        response.headers["Cache-Control"] = "no-store"
    if settings.APP_ENV == "production" or settings.COOKIE_SECURE:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


register_exception_handlers(app)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
    )


@app.get("/health/ready", response_model=ReadinessResponse, tags=["Health"])
async def readiness_check() -> JSONResponse:
    db_ok = await check_database_health()
    payload = ReadinessResponse(
        status="ready" if db_ok else "degraded",
        database="connected" if db_ok else "disconnected",
        google_oauth_configured=settings.is_google_oauth_configured,
        microsoft_oauth_configured=settings.is_microsoft_oauth_configured,
        openai_configured=settings.is_openai_configured,
    )
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload.model_dump())
