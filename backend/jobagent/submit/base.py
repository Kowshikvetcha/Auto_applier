"""
Base class for all submitters.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Optional


class SubmitResult(StrEnum):
    SUBMITTED = "SUBMITTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    FAILED = "FAILED"
    CAPTCHA = "CAPTCHA"


@dataclass
class SubmitResponse:
    result: SubmitResult
    submit_method: str
    request_data: dict[str, Any]
    response_data: dict[str, Any]
    error_message: str = ""
    screenshot_path: Optional[Path] = None


class BaseSubmitter(ABC):
    """Abstract base for all submitters."""

    @abstractmethod
    async def submit(
        self,
        apply_url: str,
        field_data: dict[str, Any],
        resume_path: Optional[Path] = None,
    ) -> SubmitResponse:
        """Submit an application and return the result."""
        ...
