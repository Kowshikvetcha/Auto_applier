"""
Onboarding API: resume upload, profile CRUD.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Annotated, Any

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.auth.deps import CurrentUser
from jobagent.config import get_settings
from jobagent.models import FileRecord, Profile, User
from jobagent.parse.extract import extract_text
from jobagent.parse.structure import parsed_profile_to_dict, structure_resume
from jobagent.store.db import get_session
from jobagent.store.repo import FileRepo, ProfileRepo, SettingsRepo, UserRepo

log = structlog.get_logger()
router = APIRouter(tags=["onboarding"])

ALLOWED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
}


class ProfileUpdateRequest(BaseModel):
    full_name: str = ""
    contact: dict[str, Any] = {}
    summary: str = ""
    skills: list[str] = []
    experience: list[dict[str, Any]] = []
    education: list[dict[str, Any]] = []
    certifications: list[dict[str, Any]] = []


class ProfileResponse(BaseModel):
    id: str
    full_name: str
    contact: dict[str, Any]
    summary: str
    skills: list[str]
    experience: list[dict[str, Any]]
    education: list[dict[str, Any]]
    certifications: list[dict[str, Any]]
    resume_file_id: str | None


@router.post("/onboarding/resume")
async def upload_resume(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
    file: UploadFile = File(...),
) -> dict:
    """Upload and parse a resume file (PDF or DOCX)."""
    settings = get_settings()

    # Validate content type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported file type: {file.content_type}. Please upload PDF or DOCX.",
        )

    # Read and validate size
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {settings.max_upload_bytes // 1024 // 1024}MB.",
        )

    # Save to file store
    user_dir = settings.file_store_path / current_user.id
    user_dir.mkdir(parents=True, exist_ok=True)

    safe_name = f"resume_{uuid.uuid4().hex[:8]}_{file.filename or 'resume'}"
    # Sanitize filename
    safe_name = "".join(c for c in safe_name if c.isalnum() or c in "._-")[:100]
    file_path = user_dir / safe_name
    file_path.write_bytes(content)

    # Store file record
    file_repo = FileRepo(session)
    file_record = FileRecord(
        user_id=current_user.id,
        filename=file.filename or safe_name,
        content_type=file.content_type,
        size_bytes=len(content),
        path=str(file_path),
    )
    file_record = await file_repo.create(file_record)

    # Extract text
    try:
        raw_text = extract_text(file_path, file.content_type)
    except Exception as e:
        log.error("onboarding.extract_error", error=str(e))
        raise HTTPException(status_code=422, detail=f"Could not extract text from file: {e}")

    # Structure with LLM
    try:
        parsed = await structure_resume(raw_text)
        profile_data = parsed_profile_to_dict(parsed)
    except Exception as e:
        log.warning("onboarding.structure_error", error=str(e))
        # Fallback: save raw text, profile empty
        profile_data = {
            "full_name": "",
            "contact": {"email": "", "phone": "", "location": "", "linkedin": "", "github": ""},
            "summary": raw_text[:500],
            "skills": [],
            "experience": [],
            "education": [],
            "certifications": [],
        }

    # Upsert profile
    profile_repo = ProfileRepo(session)
    profile = Profile(
        user_id=current_user.id,
        raw_text=raw_text,
        resume_file_id=file_record.id,
        **profile_data,
    )
    profile = await profile_repo.upsert(profile)

    log.info("onboarding.resume_parsed", user_id=current_user.id, file_id=file_record.id)
    return {
        "file_id": file_record.id,
        "profile": ProfileResponse(
            id=profile.id,
            full_name=profile.full_name,
            contact=profile.contact,
            summary=profile.summary,
            skills=profile.skills,
            experience=profile.experience,
            education=profile.education,
            certifications=profile.certifications,
            resume_file_id=profile.resume_file_id,
        ).model_dump(),
    }


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProfileResponse:
    repo = ProfileRepo(session)
    profile = await repo.get(current_user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found. Please upload your resume first.")
    return ProfileResponse(
        id=profile.id,
        full_name=profile.full_name,
        contact=profile.contact,
        summary=profile.summary,
        skills=profile.skills,
        experience=profile.experience,
        education=profile.education,
        certifications=profile.certifications,
        resume_file_id=profile.resume_file_id,
    )


@router.put("/profile", response_model=ProfileResponse)
async def update_profile(
    body: ProfileUpdateRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ProfileResponse:
    repo = ProfileRepo(session)
    existing = await repo.get(current_user.id)
    if not existing:
        existing = Profile(user_id=current_user.id)

    existing.full_name = body.full_name
    existing.contact = body.contact
    existing.summary = body.summary
    existing.skills = body.skills
    existing.experience = body.experience
    existing.education = body.education
    existing.certifications = body.certifications

    profile = await repo.upsert(existing)
    return ProfileResponse(
        id=profile.id,
        full_name=profile.full_name,
        contact=profile.contact,
        summary=profile.summary,
        skills=profile.skills,
        experience=profile.experience,
        education=profile.education,
        certifications=profile.certifications,
        resume_file_id=profile.resume_file_id,
    )
