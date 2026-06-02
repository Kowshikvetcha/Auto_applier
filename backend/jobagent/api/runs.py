"""
Runs API: list runs, trigger a new run.
"""

from __future__ import annotations

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.auth.deps import CurrentUser
from jobagent.store.db import get_session
from jobagent.store.repo import RunRepo

log = structlog.get_logger()
router = APIRouter(prefix="/runs", tags=["runs"])


class RunItem(BaseModel):
    id: str
    status: str
    trigger: str
    sourced_count: int
    matched_count: int
    tailored_count: int
    submitted_count: int
    review_count: int
    failed_count: int
    error_message: str
    started_at: str
    completed_at: str | None


@router.get("", response_model=list[RunItem])
async def list_runs(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[RunItem]:
    repo = RunRepo(session)
    runs = await repo.list(current_user.id, limit=30)
    return [
        RunItem(
            id=r.id,
            status=r.status,
            trigger=r.trigger,
            sourced_count=r.sourced_count,
            matched_count=r.matched_count,
            tailored_count=r.tailored_count,
            submitted_count=r.submitted_count,
            review_count=r.review_count,
            failed_count=r.failed_count,
            error_message=r.error_message,
            started_at=r.started_at.isoformat(),
            completed_at=r.completed_at.isoformat() if r.completed_at else None,
        )
        for r in runs
    ]


@router.post("/trigger")
async def trigger_run(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Trigger an immediate pipeline run for the current user."""
    if not current_user.onboarding_complete:
        raise HTTPException(status_code=400, detail="Complete onboarding before triggering a run")

    try:
        from jobagent.scheduler import get_scheduler
        scheduler = get_scheduler()
        await scheduler.run_now(current_user.id)
        log.info("runs.triggered", user_id=current_user.id)
        return {"ok": True, "message": "Run started in background"}
    except Exception as e:
        log.error("runs.trigger_error", user_id=current_user.id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to trigger run: {e}")


@router.get("/stats/dashboard")
async def dashboard_stats(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Get aggregated stats for the dashboard."""
    from jobagent.store.repo import ApplicationRepo, RunRepo
    app_repo = ApplicationRepo(session)
    run_repo = RunRepo(session)

    counts = await app_repo.count_by_status(current_user.id)
    week_applied = await app_repo.count_submitted_this_week(current_user.id)
    latest_run = await run_repo.get_latest(current_user.id)

    return {
        "total_matched": sum(counts.values()),
        "awaiting_review": counts.get("NEEDS_REVIEW", 0),
        "applied_this_week": week_applied,
        "total_submitted": counts.get("SUBMITTED", 0),
        "total_failed": counts.get("FAILED", 0),
        "total_skipped": counts.get("SKIPPED", 0),
        "latest_run": {
            "id": latest_run.id,
            "status": latest_run.status,
            "started_at": latest_run.started_at.isoformat(),
            "completed_at": latest_run.completed_at.isoformat() if latest_run.completed_at else None,
        } if latest_run else None,
    }
