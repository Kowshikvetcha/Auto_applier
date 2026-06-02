"""
FastAPI application entry point.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from jobagent.api.auth import router as auth_router
from jobagent.api.onboarding import router as onboarding_router
from jobagent.api.jobs import router as jobs_router
from jobagent.api.applications import router as applications_router
from jobagent.api.settings import router as settings_router
from jobagent.api.runs import router as runs_router
from jobagent.api.files import router as files_router
from jobagent.config import get_settings
from jobagent.store.db import create_db_tables

# Configure structlog
structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(20),
    processors=[
        structlog.processors.TimeStamper(fmt="ISO"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer() if not get_settings().is_dev else structlog.dev.ConsoleRenderer(),
    ],
)

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    log.info("app.startup")
    await create_db_tables()

    # Start scheduler in-process (skip if RUN_MODE=worker)
    import os
    if os.getenv("RUN_MODE") != "worker":
        try:
            from jobagent.scheduler import get_scheduler
            scheduler = get_scheduler()
            await scheduler.start()
            log.info("scheduler.started_in_api_process")
        except Exception as e:
            log.warning("scheduler.failed_to_start", error=str(e))

    yield

    # Shutdown logic
    try:
        from jobagent.scheduler import get_scheduler
        get_scheduler().stop()
    except Exception:
        pass
    log.info("app.shutdown")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Auto-Apply Job Agent API",
        description="Multi-user automated job application system",
        version="1.1.0",
        docs_url="/docs" if settings.is_dev else None,
        redoc_url="/redoc" if settings.is_dev else None,
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(auth_router, prefix="/api")
    app.include_router(onboarding_router, prefix="/api")
    app.include_router(jobs_router, prefix="/api")
    app.include_router(applications_router, prefix="/api")
    app.include_router(settings_router, prefix="/api")
    app.include_router(runs_router, prefix="/api")
    app.include_router(files_router, prefix="/api")

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": "1.1.0"}

    return app


app = create_app()
