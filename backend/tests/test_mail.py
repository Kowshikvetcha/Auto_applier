import pytest
import pytest_asyncio
import uuid
from unittest.mock import patch
from datetime import datetime, timezone, timedelta

from jobagent.models import User, Application, ApplicationStatus, Job, SourcePolicy
from jobagent.store.db import create_db_tables, AsyncSessionLocal
from jobagent.store.repo import UserRepo, SettingsRepo, ApplicationRepo, JobRepo
from jobagent.mail import notify_review_needed, notify_run_failed, notify_weekly_digest, send_raw_email


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture
async def session_db():
    await create_db_tables()
    async with AsyncSessionLocal() as session:
        yield session


@pytest.mark.anyio
async def test_send_raw_email_mock_logging():
    with patch("jobagent.mail.log") as mock_log:
        send_raw_email("test@example.com", "Test Subject", "Test Body")
        mock_log.info.assert_called_once_with(
            "mail.send_mock", to="test@example.com", subject="Test Subject", text="Test Body"
        )


@pytest.mark.anyio
async def test_notify_review_needed(session_db):
    user_repo = UserRepo(session_db)
    settings_repo = SettingsRepo(session_db)

    unique_email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    user = User(email=unique_email, password_hash="hash")
    user = await user_repo.create(user)

    settings = await settings_repo.get_or_create(user.id)
    settings.notifications = {"email_review_needed": True}
    await settings_repo.update(settings)
    await session_db.commit()

    with patch("jobagent.mail.send_email_async") as mock_send:
        await notify_review_needed(user.id, 5, session_db)
        mock_send.assert_called_once()
        args = mock_send.call_args[0]
        assert args[0] == unique_email
        assert "5" in args[1]
        assert "applications need your review" in args[1]


@pytest.mark.anyio
async def test_notify_run_failed(session_db):
    user_repo = UserRepo(session_db)
    settings_repo = SettingsRepo(session_db)

    unique_email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    user = User(email=unique_email, password_hash="hash")
    user = await user_repo.create(user)

    settings = await settings_repo.get_or_create(user.id)
    settings.notifications = {"email_run_failed": True}
    await settings_repo.update(settings)
    await session_db.commit()

    with patch("jobagent.mail.send_email_async") as mock_send:
        await notify_run_failed(user.id, "Database connection timeout", session_db)
        mock_send.assert_called_once()
        args = mock_send.call_args[0]
        assert args[0] == unique_email
        assert "Run Failed" in args[1]
        assert "Database connection timeout" in args[2]


@pytest.mark.anyio
async def test_notify_weekly_digest(session_db):
    user_repo = UserRepo(session_db)
    settings_repo = SettingsRepo(session_db)
    app_repo = ApplicationRepo(session_db)
    job_repo = JobRepo(session_db)

    unique_email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    user = User(email=unique_email, password_hash="hash")
    user = await user_repo.create(user)

    settings = await settings_repo.get_or_create(user.id)
    settings.notifications = {"email_weekly_digest": True}
    await settings_repo.update(settings)

    job = Job(
        id=f"job-{uuid.uuid4().hex[:8]}",
        user_id=user.id,
        source="lever",
        source_job_id="lever-1",
        source_policy=SourcePolicy.AUTO_SUBMIT,
        company="ACME Corp",
        title="Engineer",
        content_hash=uuid.uuid4().hex,
        apply_url="http://example.com",
    )
    job = await job_repo.create(job)

    app = Application(
        user_id=user.id,
        job_id=job.id,
        status=ApplicationStatus.SUBMITTED,
        submitted_at=datetime.now(timezone.utc) - timedelta(days=2),
    )
    await app_repo.create(app)
    await session_db.commit()

    with patch("jobagent.mail.send_email_async") as mock_send:
        await notify_weekly_digest(user.id, session_db)
        mock_send.assert_called_once()
        args = mock_send.call_args[0]
        assert args[0] == unique_email
        assert "Weekly Digest" in args[1]
        assert "1" in args[2]
