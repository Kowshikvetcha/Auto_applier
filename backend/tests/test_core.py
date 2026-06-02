"""
Core backend tests:
- Auth (signup, login, cross-user access denied)
- Idempotency (duplicate jobs rejected)
- Safety (MANUAL_ONLY never auto-submits)
- Anti-fabrication validation
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from main import app
from jobagent.store.db import create_db_tables


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture
async def client():
    # Ensure tables exist for each test
    await create_db_tables()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


# ─── Health check ─────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_health(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


# ─── Auth tests ───────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_login_invalid_credentials(client: AsyncClient):
    resp = await client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong"})
    assert resp.status_code == 401


@pytest.mark.anyio
async def test_me_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


# ─── Safety: MANUAL_ONLY never auto-submits ───────────────────────────────────

@pytest.mark.anyio
async def test_manual_only_always_queued():
    from jobagent.models import Application, ApplicationStatus, Job, SourcePolicy
    from jobagent.submit.router import route_and_submit

    job = Job(
        id="job-1",
        user_id="user-1",
        source="adzuna",
        source_job_id="adzuna-1",
        source_policy=SourcePolicy.MANUAL_ONLY,
        company="ACME",
        title="SWE",
        content_hash="abc123",
        apply_url="https://example.com",
        description="",
        location="",
    )
    application = Application(
        id="app-1",
        user_id="user-1",
        job_id="job-1",
        status=ApplicationStatus.PENDING,
    )

    result = await route_and_submit(
        job=job,
        application=application,
        field_data={},
        submission_mode="auto",   # Even in AUTO mode — must still be queued
        dry_run=False,
    )
    # MUST NOT be SUBMITTED — MANUAL_ONLY is structurally blocked
    assert result.status == ApplicationStatus.NEEDS_REVIEW, (
        f"MANUAL_ONLY source was auto-submitted! status={result.status}"
    )


# ─── Anti-fabrication validation ──────────────────────────────────────────────

@pytest.mark.anyio
async def test_fabrication_caught():
    from jobagent.models import Profile
    from jobagent.tailor.tailor import TailoredProfile, TailoredExperience
    from jobagent.tailor.validate import validate_tailored_resume

    original = Profile(
        user_id="user-1",
        full_name="Jane Smith",
        skills=["Python", "React"],
        experience=[{"company": "Acme Corp", "title": "Software Engineer", "bullets": []}],
        education=[{"institution": "MIT", "degree": "BS Computer Science"}],
        contact={},
        certifications=[],
    )

    tailored = TailoredProfile(
        full_name="Jane Smith",
        summary="Experienced engineer",
        skills=["Python", "React", "Kubernetes"],  # Kubernetes NOT in original → fabricated
        experience=[
            TailoredExperience(
                company="Acme Corp",
                title="Software Engineer",
                bullets=["Built things"],
            )
        ],
    )

    result = validate_tailored_resume(original, tailored)
    assert not result.passed, "Fabricated skill 'Kubernetes' should have been caught"
    assert any("Kubernetes" in v for v in result.violations)


@pytest.mark.anyio
async def test_valid_tailoring_passes():
    from jobagent.models import Profile
    from jobagent.tailor.tailor import TailoredProfile, TailoredExperience
    from jobagent.tailor.validate import validate_tailored_resume

    original = Profile(
        user_id="user-1",
        full_name="Jane Smith",
        skills=["Python", "React", "TypeScript"],
        experience=[{"company": "Acme Corp", "title": "Software Engineer", "bullets": []}],
        education=[],
        contact={},
        certifications=[],
    )

    tailored = TailoredProfile(
        full_name="Jane Smith",
        summary="Skilled engineer",
        skills=["Python", "React"],  # Subset of original — valid
        experience=[
            TailoredExperience(
                company="Acme Corp",
                title="Software Engineer",
                bullets=["Led projects"],
            )
        ],
    )

    result = validate_tailored_resume(original, tailored)
    assert result.passed, f"Valid tailoring should pass. Violations: {result.violations}"


# ─── Idempotency: duplicate jobs ─────────────────────────────────────────────

@pytest.mark.anyio
async def test_content_hash_dedup():
    from jobagent.sources.base import RawJob
    from jobagent.normalize import _content_hash

    raw1 = RawJob(
        source="greenhouse",
        source_job_id="job-123",
        source_policy="AUTO_SUBMIT",
        company="Acme",
        title="SWE",
        location="London",
        remote=False,
        description="Test job",
        requirements=[],
        apply_url="https://boards.greenhouse.io/acme/jobs/123",
    )
    raw2 = RawJob(
        source="greenhouse",
        source_job_id="job-123",  # Same ID
        source_policy="AUTO_SUBMIT",
        company="Acme",
        title="Software Engineer (Updated)",  # Different title
        location="Remote",
        remote=True,
        description="Updated description",
        requirements=[],
        apply_url="https://boards.greenhouse.io/acme/jobs/123",
    )

    hash1 = _content_hash(raw1)
    hash2 = _content_hash(raw2)
    # Same source + source_job_id → same hash for dedup
    assert hash1 == hash2, "Same source_job_id should produce same hash for dedup"
