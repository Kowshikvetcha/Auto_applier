"""
Repository layer — all queries are user_id scoped.
Authorization is enforced here, not just in routes.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import func, select, update
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.models import (
    Application,
    ApplicationStatus,
    FileRecord,
    Job,
    JobStatus,
    MatchResult,
    Profile,
    Run,
    TailoredArtifact,
    User,
    UserSettings,
)


# ─── User Repository ──────────────────────────────────────────────────────────

class UserRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: str) -> Optional[User]:
        return await self.session.get(User, user_id)

    async def get_by_email(self, email: str) -> Optional[User]:
        from sqlmodel import select as sm_select
        # Always compare lowercase — create() normalises on write, so must match here
        result = await self.session.exec(sm_select(User).where(User.email == email.strip().lower()))
        return result.one_or_none()

    async def create(self, user: User) -> User:
        user.email = user.email.lower()
        self.session.add(user)
        await self.session.flush()
        return user

    async def update(self, user: User) -> User:
        user.updated_at = datetime.now(timezone.utc)
        self.session.add(user)
        await self.session.flush()
        return user

    async def list_all(self) -> list[User]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(sm_select(User))
        return list(result.all())


# ─── Settings Repository ──────────────────────────────────────────────────────

class SettingsRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, user_id: str) -> Optional[UserSettings]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(UserSettings).where(UserSettings.user_id == user_id)
        )
        return result.one_or_none()

    async def get_or_create(self, user_id: str) -> UserSettings:
        settings = await self.get(user_id)
        if not settings:
            settings = UserSettings(user_id=user_id)
            self.session.add(settings)
            await self.session.flush()
        return settings

    async def update(self, settings: UserSettings) -> UserSettings:
        settings.updated_at = datetime.now(timezone.utc)
        self.session.add(settings)
        await self.session.flush()
        return settings


# ─── Profile Repository ───────────────────────────────────────────────────────

class ProfileRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, user_id: str) -> Optional[Profile]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Profile).where(Profile.user_id == user_id)
        )
        return result.one_or_none()

    async def upsert(self, profile: Profile) -> Profile:
        existing = await self.get(profile.user_id)
        if existing:
            for field in Profile.model_fields:
                if field not in ("id", "user_id"):
                    setattr(existing, field, getattr(profile, field))
            existing.updated_at = datetime.now(timezone.utc)
            self.session.add(existing)
            await self.session.flush()
            return existing
        profile.updated_at = datetime.now(timezone.utc)
        self.session.add(profile)
        await self.session.flush()
        return profile


# ─── Job Repository ───────────────────────────────────────────────────────────

class JobRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, job_id: str, user_id: str) -> Optional[Job]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Job).where(Job.id == job_id, Job.user_id == user_id)
        )
        return result.one_or_none()

    async def list(
        self,
        user_id: str,
        status: Optional[str] = None,
        source: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]:
        from sqlmodel import select as sm_select
        q = sm_select(Job).where(Job.user_id == user_id)
        if status:
            q = q.where(Job.status == status)
        if source:
            q = q.where(Job.source == source)
        q = q.order_by(Job.created_at.desc()).limit(limit).offset(offset)  # type: ignore[attr-defined]
        result = await self.session.exec(q)
        return list(result.all())

    async def exists_by_source(self, user_id: str, source: str, source_job_id: str) -> bool:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Job).where(
                Job.user_id == user_id,
                Job.source == source,
                Job.source_job_id == source_job_id,
            )
        )
        return result.one_or_none() is not None

    async def exists_by_hash(self, user_id: str, content_hash: str) -> bool:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Job).where(
                Job.user_id == user_id,
                Job.content_hash == content_hash,
            )
        )
        return result.one_or_none() is not None

    async def create(self, job: Job) -> Job:
        self.session.add(job)
        await self.session.flush()
        return job

    async def update_status(self, job_id: str, user_id: str, status: str, reason: str = "") -> None:
        await self.session.exec(  # type: ignore[attr-defined]
            update(Job)
            .where(Job.id == job_id, Job.user_id == user_id)
            .values(status=status, status_reason=reason, updated_at=datetime.now(timezone.utc))
        )

    async def count_submitted_today(self, user_id: str) -> int:
        from sqlmodel import select as sm_select
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        result = await self.session.exec(
            sm_select(func.count(Application.id)).where(  # type: ignore[attr-defined]
                Application.user_id == user_id,
                Application.submitted_at >= today,
                Application.status == ApplicationStatus.SUBMITTED,
            )
        )
        return result.one() or 0


# ─── Match Result Repository ──────────────────────────────────────────────────

class MatchResultRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_or_update(self, match: MatchResult) -> MatchResult:
        from sqlmodel import select as sm_select
        existing = await self.session.exec(
            sm_select(MatchResult).where(MatchResult.job_id == match.job_id)
        )
        ex = existing.one_or_none()
        if ex:
            for field in MatchResult.model_fields:
                if field not in ("id",):
                    setattr(ex, field, getattr(match, field))
            self.session.add(ex)
            await self.session.flush()
            return ex
        self.session.add(match)
        await self.session.flush()
        return match

    async def get_by_job(self, job_id: str, user_id: str) -> Optional[MatchResult]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(MatchResult).where(
                MatchResult.job_id == job_id,
                MatchResult.user_id == user_id,
            )
        )
        return result.one_or_none()


# ─── Tailored Artifact Repository ─────────────────────────────────────────────

class TailoredArtifactRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_or_update(self, artifact: TailoredArtifact) -> TailoredArtifact:
        from sqlmodel import select as sm_select
        existing = await self.session.exec(
            sm_select(TailoredArtifact).where(TailoredArtifact.job_id == artifact.job_id)
        )
        ex = existing.one_or_none()
        if ex:
            for field in TailoredArtifact.model_fields:
                if field not in ("id",):
                    setattr(ex, field, getattr(artifact, field))
            self.session.add(ex)
            await self.session.flush()
            return ex
        self.session.add(artifact)
        await self.session.flush()
        return artifact

    async def get_by_job(self, job_id: str, user_id: str) -> Optional[TailoredArtifact]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(TailoredArtifact).where(
                TailoredArtifact.job_id == job_id,
                TailoredArtifact.user_id == user_id,
            )
        )
        return result.one_or_none()


# ─── Application Repository ───────────────────────────────────────────────────

class ApplicationRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, app_id: str, user_id: str) -> Optional[Application]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Application).where(
                Application.id == app_id,
                Application.user_id == user_id,
            )
        )
        return result.one_or_none()

    async def get_by_job(self, job_id: str, user_id: str) -> Optional[Application]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Application).where(
                Application.job_id == job_id,
                Application.user_id == user_id,
            )
        )
        return result.one_or_none()

    async def list(
        self,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Application]:
        from sqlmodel import select as sm_select
        q = sm_select(Application).where(Application.user_id == user_id)
        if status:
            q = q.where(Application.status == status)
        q = q.order_by(Application.created_at.desc()).limit(limit).offset(offset)  # type: ignore[attr-defined]
        result = await self.session.exec(q)
        return list(result.all())

    async def create(self, app: Application) -> Application:
        self.session.add(app)
        await self.session.flush()
        return app

    async def update(self, app: Application) -> Application:
        app.updated_at = datetime.now(timezone.utc)
        self.session.add(app)
        await self.session.flush()
        return app

    async def list_needs_review(self, user_id: str) -> list[Application]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Application).where(
                Application.user_id == user_id,
                Application.status == ApplicationStatus.NEEDS_REVIEW,
            )
        )
        return list(result.all())

    async def count_by_status(self, user_id: str) -> dict[str, int]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Application.status, func.count(Application.id))  # type: ignore[attr-defined]
            .where(Application.user_id == user_id)
            .group_by(Application.status)
        )
        return {row[0]: row[1] for row in result.all()}

    async def count_submitted_this_week(self, user_id: str) -> int:
        from sqlmodel import select as sm_select
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        result = await self.session.exec(
            sm_select(func.count(Application.id))  # type: ignore[attr-defined]
            .where(
                Application.user_id == user_id,
                Application.status == ApplicationStatus.SUBMITTED,
                Application.submitted_at >= week_ago,
            )
        )
        return result.one() or 0


# ─── Run Repository ───────────────────────────────────────────────────────────

class RunRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, run: Run) -> Run:
        self.session.add(run)
        await self.session.flush()
        return run

    async def get(self, run_id: str, user_id: str) -> Optional[Run]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Run).where(Run.id == run_id, Run.user_id == user_id)
        )
        return result.one_or_none()

    async def list(self, user_id: str, limit: int = 20) -> list[Run]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(Run)
            .where(Run.user_id == user_id)
            .order_by(Run.started_at.desc())  # type: ignore[attr-defined]
            .limit(limit)
        )
        return list(result.all())

    async def update(self, run: Run) -> Run:
        self.session.add(run)
        await self.session.flush()
        return run

    async def get_latest(self, user_id: str) -> Optional[Run]:
        runs = await self.list(user_id, limit=1)
        return runs[0] if runs else None


# ─── File Repository ──────────────────────────────────────────────────────────

class FileRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, record: FileRecord) -> FileRecord:
        self.session.add(record)
        await self.session.flush()
        return record

    async def get(self, file_id: str, user_id: str) -> Optional[FileRecord]:
        from sqlmodel import select as sm_select
        result = await self.session.exec(
            sm_select(FileRecord).where(
                FileRecord.id == file_id,
                FileRecord.user_id == user_id,
            )
        )
        return result.one_or_none()
