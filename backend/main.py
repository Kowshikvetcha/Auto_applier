"""
FastAPI application entry point.
"""

from __future__ import annotations

import os
import traceback
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from jobagent.api.auth import router as auth_router
from jobagent.api.onboarding import router as onboarding_router
from jobagent.api.jobs import router as jobs_router
from jobagent.api.applications import router as applications_router
from jobagent.api.settings import router as settings_router
from jobagent.api.runs import router as runs_router
from jobagent.api.files import router as files_router
from jobagent.config import get_settings
from jobagent.store.db import create_db_tables, engine

settings = get_settings()

# Configure structlog once at module level (before any logging calls)
structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(20),
    processors=[
        structlog.processors.TimeStamper(fmt="ISO"),
        structlog.processors.add_log_level,
        structlog.dev.ConsoleRenderer() if settings.is_dev
        else structlog.processors.JSONRenderer(),
    ],
)

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────
    log.info("app.startup", env=settings.app_env)

    # Validate required config early so problems surface immediately
    try:
        settings.validate_required()
    except ValueError as exc:
        log.error("app.config_error", detail=str(exc))
        raise  # abort startup — don't run with bad config

    await create_db_tables()

    if os.getenv("RUN_MODE") != "worker":
        try:
            from jobagent.scheduler import get_scheduler
            scheduler = get_scheduler()
            await scheduler.start()
            log.info("scheduler.started_in_api_process")
        except Exception as exc:
            log.warning("scheduler.failed_to_start", error=str(exc))

    yield

    # ── Shutdown ──────────────────────────────────────────────────────────
    try:
        from jobagent.scheduler import get_scheduler
        get_scheduler().stop()
    except Exception:
        pass
    log.info("app.shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Auto-Apply Job Agent API",
        description="Multi-user automated job application system",
        version="1.1.0",
        docs_url="/docs" if settings.is_dev else None,
        redoc_url="/redoc" if settings.is_dev else None,
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Exception handlers ────────────────────────────────────────────────

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        """Return 422 with structured, human-readable field errors."""
        log.info(
            "request.validation_error",
            method=request.method,
            url=str(request.url),
            errors=exc.errors(),
        )
        return JSONResponse(
            status_code=422,
            content={"detail": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Catch-all: log the full traceback, return a safe 500 to the client."""
        log.error(
            "unhandled_exception",
            method=request.method,
            url=str(request.url),
            error=str(exc),
            traceback=traceback.format_exc(),
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred. Please try again later."},
        )

    # ── Routers ───────────────────────────────────────────────────────────
    app.include_router(auth_router, prefix="/api")
    app.include_router(onboarding_router, prefix="/api")
    app.include_router(jobs_router, prefix="/api")
    app.include_router(applications_router, prefix="/api")
    app.include_router(settings_router, prefix="/api")
    app.include_router(runs_router, prefix="/api")
    app.include_router(files_router, prefix="/api")

    # ── Health check ──────────────────────────────────────────────────────

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        """Liveness + readiness probe.  Checks DB reachability."""
        from sqlalchemy import text
        db_ok = False
        db_error: str | None = None
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            db_ok = True
        except Exception as exc:
            db_error = str(exc)
            log.warning("health.db_unreachable", error=db_error)

        return {
            "status": "ok" if db_ok else "degraded",
            "version": "1.1.0",
            "db": db_ok,
            **({"db_error": db_error} if db_error and settings.is_dev else {}),
        }

    return app


app = create_app()
