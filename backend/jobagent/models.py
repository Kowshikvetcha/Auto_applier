"""
Data models for Auto-Apply Job Agent.
All user-scoped tables carry user_id; every repository method filters on it.
"""

import uuid
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, List, Optional

from sqlmodel import Column, Field, JSON, Relationship, SQLModel


# ─── Enums ────────────────────────────────────────────────────────────────────

class JobStatus(StrEnum):
    SOURCED = "SOURCED"
    RANKED = "RANKED"
    FILTERED_OUT = "FILTERED_OUT"
    TAILORED = "TAILORED"
    READY = "READY"
    SUBMITTING = "SUBMITTING"
    SUBMITTED = "SUBMITTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class ApplicationStatus(StrEnum):
    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class SubmissionMode(StrEnum):
    AUTO = "auto"
    REVIEW = "review"


class SourcePolicy(StrEnum):
    AUTO_SUBMIT = "AUTO_SUBMIT"
    MANUAL_ONLY = "MANUAL_ONLY"


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"


# ─── User ─────────────────────────────────────────────────────────────────────

class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    email: str = Field(unique=True, index=True)
    password_hash: str
    role: str = Field(default=UserRole.USER)
    onboarding_complete: bool = Field(default=False)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    settings: Optional["UserSettings"] = Relationship(back_populates="user")
    profile: Optional["Profile"] = Relationship(back_populates="user")
    jobs: List["Job"] = Relationship(back_populates="user")
    applications: List["Application"] = Relationship(back_populates="user")
    runs: List["Run"] = Relationship(back_populates="user")


class UserSettings(SQLModel, table=True):
    __tablename__ = "user_settings"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id", unique=True, index=True)

    # Search preferences
    search: dict[str, Any] = Field(
        default_factory=lambda: {
            "titles": [],
            "exclude_titles": [],
            "locations": [],
            "remote_only": False,
        },
        sa_column=Column(JSON),
    )

    # Source config (company → resolved ATS board token, broad_search flag)
    sources: dict[str, Any] = Field(
        default_factory=lambda: {
            "companies": [],  # [{name, source, board_token}]
            "broad_search": False,
        },
        sa_column=Column(JSON),
    )

    # Standard application answers
    standard_answers: dict[str, Any] = Field(
        default_factory=lambda: {
            "work_authorization": "",
            "needs_sponsorship": False,
            "salary_expectation": None,
            "notice_period_days": 0,
            "willing_to_relocate": False,
            "eeo": {},
        },
        sa_column=Column(JSON),
    )

    # Matching preferences
    match_prefs: dict[str, Any] = Field(
        default_factory=lambda: {
            "min_score": 0.62,
            "max_applications_per_day": 20,
            "weights": {
                "semantic": 0.5,
                "skill": 0.25,
                "title": 0.15,
                "recency": 0.10,
            },
        },
        sa_column=Column(JSON),
    )

    submission_mode: str = Field(default=SubmissionMode.REVIEW)
    schedule_cron: str = Field(default="0 */6 * * *")  # every 6h

    notifications: dict[str, Any] = Field(
        default_factory=lambda: {
            "email_review_needed": True,
            "email_weekly_digest": True,
            "email_run_failed": True,
        },
        sa_column=Column(JSON),
    )

    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: Optional[User] = Relationship(back_populates="settings")


# ─── Profile ──────────────────────────────────────────────────────────────────

class Profile(SQLModel, table=True):
    __tablename__ = "profiles"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id", unique=True, index=True)
    full_name: str = Field(default="")
    contact: dict[str, Any] = Field(
        default_factory=lambda: {"email": "", "phone": "", "location": "", "linkedin": "", "github": ""},
        sa_column=Column(JSON),
    )
    summary: str = Field(default="")
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    experience: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    education: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    certifications: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    raw_text: str = Field(default="")
    resume_file_id: Optional[str] = Field(default=None)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: Optional[User] = Relationship(back_populates="profile")


# ─── Job ──────────────────────────────────────────────────────────────────────

class Job(SQLModel, table=True):
    __tablename__ = "jobs"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)

    # Source info
    source: str  # greenhouse, lever, ashby, adzuna
    source_job_id: str
    source_policy: str = Field(default=SourcePolicy.AUTO_SUBMIT)
    apply_url: str = Field(default="")
    api_apply_url: str = Field(default="")

    # Job details
    company: str
    title: str
    location: str = Field(default="")
    remote: bool = Field(default=False)
    description: str = Field(default="")
    requirements: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    compensation: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    posted_at: Optional[datetime] = Field(default=None)

    # Dedup
    content_hash: str = Field(index=True)

    # State machine
    status: str = Field(default=JobStatus.SOURCED, index=True)
    status_reason: str = Field(default="")

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: Optional[User] = Relationship(back_populates="jobs")
    match_result: Optional["MatchResult"] = Relationship(back_populates="job")
    tailored_artifact: Optional["TailoredArtifact"] = Relationship(back_populates="job")
    application: Optional["Application"] = Relationship(back_populates="job")


# ─── Match Result ─────────────────────────────────────────────────────────────

class MatchResult(SQLModel, table=True):
    __tablename__ = "match_results"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    job_id: str = Field(foreign_key="jobs.id", unique=True, index=True)
    user_id: str = Field(foreign_key="users.id", index=True)

    total_score: float = Field(default=0.0)
    semantic_score: float = Field(default=0.0)
    skill_score: float = Field(default=0.0)
    title_score: float = Field(default=0.0)
    recency_score: float = Field(default=0.0)

    matched_skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    missing_skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    match_reasons: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    job: Optional[Job] = Relationship(back_populates="match_result")


# ─── Tailored Artifact ────────────────────────────────────────────────────────

class TailoredArtifact(SQLModel, table=True):
    __tablename__ = "tailored_artifacts"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    job_id: str = Field(foreign_key="jobs.id", unique=True, index=True)
    user_id: str = Field(foreign_key="users.id", index=True)

    tailored_profile: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    cover_letter: str = Field(default="")
    screening_answers: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    resume_pdf_id: Optional[str] = Field(default=None)
    validation_passed: bool = Field(default=False)
    validation_notes: str = Field(default="")

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    job: Optional[Job] = Relationship(back_populates="tailored_artifact")


# ─── Application ──────────────────────────────────────────────────────────────

class Application(SQLModel, table=True):
    __tablename__ = "applications"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    job_id: str = Field(foreign_key="jobs.id", unique=True, index=True)
    run_id: Optional[str] = Field(default=None, foreign_key="runs.id")

    status: str = Field(default=ApplicationStatus.PENDING, index=True)
    submit_method: str = Field(default="")  # api, browser, manual
    attempts: int = Field(default=0)
    max_attempts: int = Field(default=3)

    # Audit trail
    request_data: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    response_data: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    screenshot_file_id: Optional[str] = Field(default=None)
    error_message: str = Field(default="")

    submitted_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: Optional[User] = Relationship(back_populates="applications")
    job: Optional[Job] = Relationship(back_populates="application")
    run: Optional["Run"] = Relationship(back_populates="applications")


# ─── Run ──────────────────────────────────────────────────────────────────────

class Run(SQLModel, table=True):
    __tablename__ = "runs"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)

    status: str = Field(default="running")  # running, completed, failed
    trigger: str = Field(default="scheduled")  # scheduled, manual

    # Stats
    sourced_count: int = Field(default=0)
    matched_count: int = Field(default=0)
    tailored_count: int = Field(default=0)
    submitted_count: int = Field(default=0)
    review_count: int = Field(default=0)
    failed_count: int = Field(default=0)
    skipped_count: int = Field(default=0)

    error_message: str = Field(default="")
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = Field(default=None)

    user: Optional[User] = Relationship(back_populates="runs")
    applications: List[Application] = Relationship(back_populates="run")


# ─── File Record ──────────────────────────────────────────────────────────────

class FileRecord(SQLModel, table=True):
    __tablename__ = "file_records"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    filename: str
    content_type: str
    size_bytes: int
    path: str  # relative to file_store_path
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
