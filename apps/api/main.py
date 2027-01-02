from contextlib import asynccontextmanager
import contextvars
import logging
import json
import time

import asyncio

import asyncpg
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers.admin import router as admin_router
from routers.error_reports import router as error_reports_router
from routers.platform_billing import router as platform_billing_router
from routers.platform_reports import router as platform_reports_router
from services import error_reports
from core.config import get_settings
from redis_client import close_redis, connect_redis
from routers.customers import router as customers_router
from core.host_tenant import subdomain_from_host as host_subdomain
from routers.invoices import router as invoices_router
from routers.advances import router as advances_router
from routers.invoice_payments import router as invoice_payments_router
from routers.invoice_returns import router as invoice_returns_router

tenant_id_ctx = contextvars.ContextVar("tenant_id", default="unknown")
trace_id_ctx = contextvars.ContextVar("trace_id", default="unknown")


class RequestContextFilter(logging.Filter):
    def filter(self, record):
        record.tenant_id = tenant_id_ctx.get()
        record.trace_id = trace_id_ctx.get()
        return True


class JsonFormatter(logging.Formatter):
    """One JSON object per line, whatever the message holds."""

    converter = time.gmtime

    def format(self, record):
        line = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%SZ"),
            "level": record.levelname,
            "message": record.getMessage(),
            "tenant_id": record.tenant_id,
            "trace_id": record.trace_id,
        }
        if record.exc_info:
            line["exception"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False)


MAX_BODY_BYTES = 2 * 1024 * 1024


class BodyLimitMiddleware:
    """Refuses a request body over 2 MB with 413. Routes can set a lower limit of their own."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        too_large = JSONResponse(status_code=413, content={"detail": "The request is too large"})
        length = headers.get(b"content-length", b"")
        if length.isdigit() and int(length) > MAX_BODY_BYTES:
            return await too_large(scope, receive, send)
        if b"transfer-encoding" not in headers:
            return await self.app(scope, receive, send)

        # No length was given: read the body here, and hand it on once it is known to fit.
        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] != "http.request":
                return  # the sender has gone
            body += message.get("body", b"")
            if len(body) > MAX_BODY_BYTES:
                return await too_large(scope, receive, send)
            more = message.get("more_body", False)
        handed_on = False

        async def replay():
            nonlocal handed_on
            if handed_on:
                return await receive()
            handed_on = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        return await self.app(scope, replay, send)


from routers.auth import router as auth_router
from routers.payments import router as payments_router
from routers.pos import router as pos_router
from routers.products import router as products_router
from routers.reports import router as reports_router
from routers.activity_reports import router as activity_reports_router
from routers.receipts import router as receipt_router
from routers.settings import router as settings_router
from routers.storefront import router as storefront_router
from routers.orders import public_router as order_requests_router
from routers.orders import router as orders_router
from routers.quotations import router as quotations_router
from routers.serials import router as serials_router
from routers.vat_deductions import router as vat_deductions_router
from routers.inventory import router as inventory_router
from routers.suppliers import router as suppliers_router
from routers.registration import router as registration_router
from routers.staff import router as staff_router
from routers.expenses import router as expenses_router
from routers.accounts import router as accounts_router
from routers.books import router as books_router
from routers.shifts import router as shifts_router
from routers.maintenance import router as maintenance_router
from routers.marketplace import router as marketplace_router
from routers.procurement import router as procurement_router
from routers.branches import router as branches_router
from routers.catalog import router as catalog_router
from routers.imports import router as imports_router
from routers.audit import router as audit_router
from routers.platform_info import router as platform_info_router


REDIS = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Configure structured JSON logging with tenant and trace context
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    handler.addFilter(RequestContextFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers = [handler]

    settings = get_settings()
    app.state.settings = settings
    settings.assert_safe_for_runtime()

    if settings.testing:
        app.state.db_pool = None
        app.state.migrate_pool = None
        app.state.redis = None
        yield
        return

    dsn = settings.normalize_dsn(settings.database_url)
    # No single query of a request may run or wait for a lock longer than this.
    limit = settings.db_query_timeout_seconds
    pool = await asyncpg.create_pool(dsn, min_size=1, max_size=settings.db_pool_size, command_timeout=limit)
    app.state.db_pool = pool

    mig = settings.migrate_database_url
    if mig:
        # Copying a shop to its own database may take minutes, so only waiting for locks is limited.
        migrate_pool = await asyncpg.create_pool(
            settings.normalize_dsn(mig),
            min_size=1,
            max_size=5,
            server_settings={"lock_timeout": f"{limit}s"},
        )
        app.state.migrate_pool = migrate_pool
    else:
        app.state.migrate_pool = None

    redis_cli = await connect_redis(settings.redis_url)
    app.state.redis = redis_cli

    yield

    await close_redis(app.state.redis)
    app.state.redis = None

    from core.db import close_all_pools
    await close_all_pools(app.state)


def _cors_from_settings() -> tuple[list[str], bool]:
    s = get_settings()
    origins = s.cors_origins_list()
    return origins, origins != ["*"]


_origins, _credentials = _cors_from_settings()

app = FastAPI(title="Shopper API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "Content-Disposition"],
)


@app.exception_handler(TimeoutError)
@app.exception_handler(asyncpg.exceptions.LockNotAvailableError)
async def timed_out(request: Request, exc: Exception):
    request.state.failure = exc
    logging.getLogger(__name__).error("Timed out: %s %s", request.method, request.url.path)
    return JSONResponse(status_code=503, content={"detail": "The server is busy. Please try again."})


@app.middleware("http")
async def tenant_context(request: Request, call_next):
    import uuid
    trace_id = str(uuid.uuid4())
    trace_id_ctx.set(trace_id)

    settings = getattr(request.app.state, "settings", None) or get_settings()
    sub = host_subdomain(
        request.headers.get("host", ""),
        platform_root_domain=settings.platform_root_domain,
        allow_dev_hosts=settings.allow_tenant_override,
    )
    if not sub:
        # Allow tenant-less access to global/platform-level endpoints
        if request.url.path == "/health" or request.url.path.startswith(("/v1/admin", "/v1/marketplace", "/v1/register", "/v1/platform-info", "/v1/tenant/payments/ipn/", "/docs", "/openapi.json")):
            sub = "global"
        else:
            return JSONResponse(
                status_code=403,
                content={"detail": "Unknown tenant subdomain"},
            )
    tenant_id_ctx.set(sub)
    request.state.trace_id = trace_id
    request.state.tenant_subdomain = sub
    try:
        response = await call_next(request)
    except Exception as exc:
        await error_reports.record_failure(request, exc)
        raise
    failure = getattr(request.state, "failure", None)
    if failure:
        await error_reports.record_failure(request, failure)
    return response


# Added last, so it runs first: a body that is too large reaches nothing else.
app.add_middleware(BodyLimitMiddleware)


@app.get("/health")
async def health(request: Request):
    settings = getattr(request.app.state, "settings", None) or get_settings()
    if settings.testing:
        return {
            "status": "ok",
            "mode": "testing",
            "services": {
                "api": "up",
                "database": "testing",
                "redis": "testing",
            },
        }

    services: dict[str, str] = {"api": "up"}
    degraded = False

    pool = getattr(request.app.state, "db_pool", None)
    if pool is None:
        services["database"] = "down"
        degraded = True
    else:
        try:
            async with asyncio.timeout(5), pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            services["database"] = "up"
        except Exception:
            services["database"] = "down"
            degraded = True

    redis_cli = getattr(request.app.state, "redis", None)
    if settings.redis_url:
        if redis_cli is None:
            services["redis"] = "down"
        else:
            try:
                await redis_cli.ping()
                services["redis"] = "up"
            except Exception:
                services["redis"] = "down"
    else:
        services["redis"] = "not_configured"

    payload = {
        "status": "degraded" if degraded else "ok",
        "services": services,
    }
    if degraded:
        return JSONResponse(status_code=503, content=payload)
    return payload


app.include_router(products_router)
app.include_router(settings_router)
app.include_router(admin_router)
app.include_router(platform_billing_router)
app.include_router(platform_reports_router)
app.include_router(auth_router)
app.include_router(pos_router)
app.include_router(payments_router)
app.include_router(reports_router)
app.include_router(activity_reports_router)
app.include_router(receipt_router)
app.include_router(customers_router)
app.include_router(storefront_router)
app.include_router(order_requests_router)
app.include_router(orders_router)
app.include_router(quotations_router)
app.include_router(vat_deductions_router)
app.include_router(serials_router)
# Payment session endpoint added below in payments_router
app.include_router(invoices_router)
app.include_router(invoice_returns_router)
app.include_router(invoice_payments_router)
app.include_router(advances_router)
app.include_router(inventory_router)
app.include_router(suppliers_router)
app.include_router(registration_router)
app.include_router(staff_router)
app.include_router(expenses_router)
app.include_router(accounts_router)
app.include_router(books_router)
app.include_router(shifts_router)
app.include_router(maintenance_router)
app.include_router(marketplace_router)
app.include_router(procurement_router)
app.include_router(branches_router)
app.include_router(catalog_router)
app.include_router(imports_router)
app.include_router(audit_router)
app.include_router(error_reports_router)
app.include_router(platform_info_router)
