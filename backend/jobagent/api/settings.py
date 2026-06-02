"""
Settings API: get and update user settings.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.auth.deps import CurrentUser
from jobagent.models import User, UserSettings
from jobagent.sources.registry import resolve_company_for_ui
from jobagent.store.db import get_session
from jobagent.store.repo import SettingsRepo, UserRepo

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsResponse(BaseModel):
    search: dict[str, Any]
    sources: dict[str, Any]
    standard_answers: dict[str, Any]
    match_prefs: dict[str, Any]
    submission_mode: str
    schedule_cron: str
    notifications: dict[str, Any]


class SettingsUpdateRequest(BaseModel):
    search: dict[str, Any] | None = None
    sources: dict[str, Any] | None = None
    standard_answers: dict[str, Any] | None = None
    match_prefs: dict[str, Any] | None = None
    submission_mode: str | None = None
    schedule_cron: str | None = None
    notifications: dict[str, Any] | None = None


@router.get("", response_model=SettingsResponse)
async def get_settings_endpoint(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SettingsResponse:
    repo = SettingsRepo(session)
    settings = await repo.get_or_create(current_user.id)
    return SettingsResponse(
        search=settings.search or {},
        sources=settings.sources or {},
        standard_answers=settings.standard_answers or {},
        match_prefs=settings.match_prefs or {},
        submission_mode=settings.submission_mode or "review",
        schedule_cron=settings.schedule_cron or "0 */6 * * *",
        notifications=settings.notifications or {},
    )


@router.put("", response_model=SettingsResponse)
async def update_settings(
    body: SettingsUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SettingsResponse:
    repo = SettingsRepo(session)
    settings = await repo.get_or_create(current_user.id)

    if body.search is not None:
        settings.search = body.search
    if body.sources is not None:
        settings.sources = body.sources
    if body.standard_answers is not None:
        settings.standard_answers = body.standard_answers
    if body.match_prefs is not None:
        settings.match_prefs = body.match_prefs
    if body.submission_mode is not None:
        if body.submission_mode not in ("auto", "review"):
            raise HTTPException(status_code=422, detail="submission_mode must be 'auto' or 'review'")
        settings.submission_mode = body.submission_mode
    if body.schedule_cron is not None:
        # Validate cron syntax before persisting — an invalid cron would crash the scheduler
        try:
            from apscheduler.triggers.cron import CronTrigger
            CronTrigger.from_crontab(body.schedule_cron)
        except (ValueError, KeyError) as exc:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid cron expression: {body.schedule_cron!r}. "
                       f"Use standard 5-field cron syntax (e.g. '0 */6 * * *'). Error: {exc}",
            )
        settings.schedule_cron = body.schedule_cron
    if body.notifications is not None:
        settings.notifications = body.notifications

    settings = await repo.update(settings)

    # Update scheduler if schedule changed
    if body.schedule_cron is not None:
        try:
            from jobagent.scheduler import get_scheduler
            scheduler = get_scheduler()
            if scheduler.scheduler.running:
                await scheduler.schedule_user(current_user.id, settings.schedule_cron)
        except Exception:
            pass  # Scheduler may not be running in API-only mode

    return SettingsResponse(
        search=settings.search or {},
        sources=settings.sources or {},
        standard_answers=settings.standard_answers or {},
        match_prefs=settings.match_prefs or {},
        submission_mode=settings.submission_mode or "review",
        schedule_cron=settings.schedule_cron or "0 */6 * * *",
        notifications=settings.notifications or {},
    )


@router.post("/complete-onboarding")
async def complete_onboarding(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Mark onboarding as complete and trigger the first run."""
    user_repo = UserRepo(session)
    current_user.onboarding_complete = True
    await user_repo.update(current_user)

    # Schedule user and trigger first run
    try:
        from jobagent.scheduler import get_scheduler
        scheduler = get_scheduler()
        settings_repo = SettingsRepo(session)
        settings = await settings_repo.get_or_create(current_user.id)
        if scheduler.scheduler.running:
            await scheduler.schedule_user(current_user.id, settings.schedule_cron or "0 */6 * * *")
            await scheduler.run_now(current_user.id)
    except Exception:
        pass

    return {"ok": True, "onboarding_complete": True}


class ResolveCompanyRequest(BaseModel):
    company_name: str


@router.post("/resolve-company")
async def resolve_company(
    body: ResolveCompanyRequest,
    current_user: CurrentUser,
) -> dict:
    """Resolve a company name to ATS board token."""
    if not body.company_name.strip():
        raise HTTPException(status_code=422, detail="company_name must not be empty")
    return resolve_company_for_ui(body.company_name.strip())
