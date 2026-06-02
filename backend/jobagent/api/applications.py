"""
Applications API: list, approve, skip.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Annotated, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.auth.deps import CurrentUser
from jobagent.models import ApplicationStatus, JobStatus
from jobagent.store.db import get_session
from jobagent.store.repo import ApplicationRepo, JobRepo, TailoredArtifactRepo

log = structlog.get_logger()
router = APIRouter(prefix="/applications", tags=["applications"])


class ApplicationItem(BaseModel):
    id: str
    job_id: str
    status: str
    submit_method: str
    attempts: int
    submitted_at: Optional[str]
    created_at: str
    error_message: str
    # Job info
    job_company: str
    job_title: str
    job_location: str
    job_source: str


class ApplicationDetail(ApplicationItem):
    request_data: dict
    response_data: dict
    cover_letter: str
    tailored_profile: dict
    screening_answers: dict


@router.get("", response_model=list[ApplicationItem])
async def list_applications(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
    status: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
) -> list[ApplicationItem]:
    app_repo = ApplicationRepo(session)
    job_repo = JobRepo(session)
    apps = await app_repo.list(current_user.id, status=status, limit=limit, offset=offset)

    result = []
    for app in apps:
        job = await job_repo.get(app.job_id, current_user.id)
        result.append(ApplicationItem(
            id=app.id,
            job_id=app.job_id,
            status=app.status,
            submit_method=app.submit_method,
            attempts=app.attempts,
            submitted_at=app.submitted_at.isoformat() if app.submitted_at else None,
            created_at=app.created_at.isoformat(),
            error_message=app.error_message,
            job_company=job.company if job else "",
            job_title=job.title if job else "",
            job_location=job.location if job else "",
            job_source=job.source if job else "",
        ))
    return result


@router.get("/{app_id}", response_model=ApplicationDetail)
async def get_application(
    app_id: str,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ApplicationDetail:
    app_repo = ApplicationRepo(session)
    job_repo = JobRepo(session)
    artifact_repo = TailoredArtifactRepo(session)

    app = await app_repo.get(app_id, current_user.id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    job = await job_repo.get(app.job_id, current_user.id)
    artifact = await artifact_repo.get_by_job(app.job_id, current_user.id)

    return ApplicationDetail(
        id=app.id,
        job_id=app.job_id,
        status=app.status,
        submit_method=app.submit_method,
        attempts=app.attempts,
        submitted_at=app.submitted_at.isoformat() if app.submitted_at else None,
        created_at=app.created_at.isoformat(),
        error_message=app.error_message,
        job_company=job.company if job else "",
        job_title=job.title if job else "",
        job_location=job.location if job else "",
        job_source=job.source if job else "",
        request_data=app.request_data or {},
        response_data=app.response_data or {},
        cover_letter=artifact.cover_letter if artifact else "",
        tailored_profile=artifact.tailored_profile if artifact else {},
        screening_answers=(artifact.screening_answers or {}).get("answers", {}) if artifact else {},
    )


@router.post("/{app_id}/approve")
async def approve_application(
    app_id: str,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Approve a NEEDS_REVIEW application and attempt submission."""
    app_repo = ApplicationRepo(session)
    job_repo = JobRepo(session)
    artifact_repo = TailoredArtifactRepo(session)

    app = await app_repo.get(app_id, current_user.id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    if app.status != ApplicationStatus.NEEDS_REVIEW:
        raise HTTPException(status_code=409, detail=f"Application is not in NEEDS_REVIEW state (current: {app.status})")

    job = await job_repo.get(app.job_id, current_user.id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    artifact = await artifact_repo.get_by_job(app.job_id, current_user.id)
    if not artifact:
        raise HTTPException(status_code=400, detail="No tailored artifact found")

    # Direct submit
    from jobagent.submit.fieldmap import build_canonical_fields, map_fields
    from jobagent.submit.api_submitter import ApiSubmitter
    from jobagent.submit.base import SubmitResult
    from jobagent.store.repo import ProfileRepo, SettingsRepo

    profile_repo = ProfileRepo(session)
    settings_repo = SettingsRepo(session)
    profile = await profile_repo.get(current_user.id)
    settings = await settings_repo.get(current_user.id)

    profile_dict = {
        "full_name": profile.full_name if profile else "",
        "contact": profile.contact if profile else {},
    }
    field_data_canonical = build_canonical_fields(
        profile=profile_dict,
        cover_letter=artifact.cover_letter,
        standard_answers=(settings.standard_answers if settings else {}) or {},
        screening_answers=(artifact.screening_answers or {}).get("answers", {}),
    )
    field_data = map_fields(job.source, field_data_canonical)

    submitter = ApiSubmitter()
    response = await submitter.submit(job.api_apply_url or job.apply_url, field_data)

    if response.result == SubmitResult.SUBMITTED:
        app.status = ApplicationStatus.SUBMITTED
        app.submitted_at = datetime.now(timezone.utc)
        await job_repo.update_status(job.id, current_user.id, JobStatus.SUBMITTED)
        log.info("application.approved_submitted", app_id=app_id, user_id=current_user.id)
    else:
        app.status = ApplicationStatus.FAILED
        app.error_message = response.error_message
        await job_repo.update_status(job.id, current_user.id, JobStatus.FAILED)

    app.request_data = response.request_data
    app.response_data = response.response_data
    await app_repo.update(app)
    return {"status": app.status, "message": "Application approved and submitted" if app.status == "SUBMITTED" else "Submission failed"}


@router.post("/{app_id}/skip")
async def skip_application(
    app_id: str,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Skip a NEEDS_REVIEW application."""
    app_repo = ApplicationRepo(session)
    job_repo = JobRepo(session)

    app = await app_repo.get(app_id, current_user.id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    if app.status != ApplicationStatus.NEEDS_REVIEW:
        raise HTTPException(status_code=409, detail="Application is not in NEEDS_REVIEW state")

    from jobagent.models import ApplicationStatus as AS
    app.status = AS.SKIPPED
    await app_repo.update(app)
    await job_repo.update_status(app.job_id, current_user.id, JobStatus.SKIPPED)
    log.info("application.skipped", app_id=app_id, user_id=current_user.id)
    return {"status": "SKIPPED"}


@router.get("/export/csv")
async def export_csv(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> StreamingResponse:
    """Export applications to CSV."""
    app_repo = ApplicationRepo(session)
    job_repo = JobRepo(session)
    apps = await app_repo.list(current_user.id, limit=1000)

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        "id", "company", "title", "location", "source", "status", "submit_method",
        "submitted_at", "created_at", "error_message"
    ])
    writer.writeheader()

    for app in apps:
        job = await job_repo.get(app.job_id, current_user.id)
        writer.writerow({
            "id": app.id,
            "company": job.company if job else "",
            "title": job.title if job else "",
            "location": job.location if job else "",
            "source": job.source if job else "",
            "status": app.status,
            "submit_method": app.submit_method,
            "submitted_at": app.submitted_at.isoformat() if app.submitted_at else "",
            "created_at": app.created_at.isoformat(),
            "error_message": app.error_message,
        })

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=applications.csv"},
    )
