"""
Queue submitter — moves applications to NEEDS_REVIEW queue.
Used for MANUAL_ONLY sources or when auto-submit is disabled.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from jobagent.submit.base import BaseSubmitter, SubmitResponse, SubmitResult


class QueueSubmitter(BaseSubmitter):
    """Moves application to the review queue instead of auto-submitting."""

    def __init__(self, reason: str = "Queued for manual review"):
        self.reason = reason

    async def submit(
        self,
        apply_url: str,
        field_data: dict[str, Any],
        resume_path: Optional[Path] = None,
    ) -> SubmitResponse:
        return SubmitResponse(
            result=SubmitResult.NEEDS_REVIEW,
            submit_method="queue",
            request_data={"url": apply_url, "reason": self.reason},
            response_data={},
            error_message=self.reason,
        )
