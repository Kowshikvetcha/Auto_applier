"""
Base class for all job source adapters.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RawJob:
    """Normalized raw job data from a source."""
    source: str
    source_job_id: str
    source_policy: str  # AUTO_SUBMIT | MANUAL_ONLY
    company: str
    title: str
    location: str
    remote: bool
    description: str
    requirements: list[str]
    apply_url: str
    api_apply_url: str = ""
    compensation: dict = field(default_factory=dict)
    posted_at: Optional[str] = None  # ISO datetime string


class BaseSourceAdapter(ABC):
    """Abstract base for all job source adapters."""

    source_name: str
    source_policy: str

    @abstractmethod
    async def fetch_jobs(
        self,
        board_token: str,
        keywords: list[str] | None = None,
        location: str | None = None,
    ) -> list[RawJob]:
        """Fetch jobs from this source for the given board/company."""
        ...

    @property
    def name(self) -> str:
        return self.source_name

    @property
    def policy(self) -> str:
        return self.source_policy
