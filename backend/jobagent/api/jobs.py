"""
Jobs API: list, filter, detail.
"""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.auth.deps import CurrentUser
from jobagent.store.db import get_session
from jobagent.store.repo import JobRepo, MatchResultRepo

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobListItem(BaseModel):
    id: str
    company: str
    title: str
    location: str
    remote: bool
    source: str
    status: str
    apply_url: str
    posted_at: Optional[str]
    match_score: Optional[float]
    match_reasons: list[str]


class JobDetail(JobListItem):
    description: str
    requirements: list[str]
    compensation: dict
    matched_skills: list[str]
    missing_skills: list[str]


@router.get("", response_model=list[JobListItem])
async def list_jobs(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
    status: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
) -> list[JobListItem]:
    job_repo = JobRepo(session)
    match_repo = MatchResultRepo(session)
    jobs = await job_repo.list(current_user.id, status=status, source=source, limit=limit, offset=offset)

    result = []
    for job in jobs:
        match = await match_repo.get_by_job(job.id, current_user.id)
        result.append(JobListItem(
            id=job.id,
            company=job.company,
            title=job.title,
            location=job.location,
            remote=job.remote,
            source=job.source,
            status=job.status,
            apply_url=job.apply_url,
            posted_at=job.posted_at.isoformat() if job.posted_at else None,
            match_score=match.total_score if match else None,
            match_reasons=match.match_reasons if match else [],
        ))
    return result


@router.get("/{job_id}", response_model=JobDetail)
async def get_job(
    job_id: str,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> JobDetail:
    job_repo = JobRepo(session)
    match_repo = MatchResultRepo(session)

    job = await job_repo.get(job_id, current_user.id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    match = await match_repo.get_by_job(job.id, current_user.id)
    return JobDetail(
        id=job.id,
        company=job.company,
        title=job.title,
        location=job.location,
        remote=job.remote,
        source=job.source,
        status=job.status,
        apply_url=job.apply_url,
        posted_at=job.posted_at.isoformat() if job.posted_at else None,
        description=job.description,
        requirements=job.requirements or [],
        compensation=job.compensation or {},
        match_score=match.total_score if match else None,
        match_reasons=match.match_reasons if match else [],
        matched_skills=match.matched_skills if match else [],
        missing_skills=match.missing_skills if match else [],
    )
