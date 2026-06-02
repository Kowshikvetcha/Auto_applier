"""
Normalizes raw jobs from source adapters into Job model instances.
Handles content hashing for deduplication.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Optional

from jobagent.models import Job
from jobagent.sources.base import RawJob


def _content_hash(raw: RawJob) -> str:
    """Generate a stable content hash for deduplication."""
    # Hash on source + source_job_id (most reliable dedup key)
    key = f"{raw.source}::{raw.source_job_id}"
    return hashlib.sha256(key.encode()).hexdigest()[:32]


def _parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parse an ISO date string and always return a timezone-aware UTC datetime."""
    if not date_str:
        return None
    # Try common ISO formats
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            naive = datetime.strptime(date_str[:len(fmt)], fmt)
            # Ensure timezone-aware — assume UTC for all source timestamps
            return naive.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            continue
    return None


def normalize_job(raw: RawJob, user_id: str) -> Job:
    """Convert a RawJob from a source adapter into a Job model instance."""
    return Job(
        user_id=user_id,
        source=raw.source,
        source_job_id=raw.source_job_id,
        source_policy=raw.source_policy,
        apply_url=raw.apply_url,
        api_apply_url=raw.api_apply_url,
        company=raw.company,
        title=raw.title,
        location=raw.location,
        remote=raw.remote,
        description=raw.description[:50000],  # truncate very long JDs
        requirements=raw.requirements,
        compensation=raw.compensation,
        posted_at=_parse_date(raw.posted_at),
        content_hash=_content_hash(raw),
        status="SOURCED",
    )
