"""
API-based submitter for ATS systems that support programmatic applications.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import httpx
import structlog

from jobagent.submit.base import BaseSubmitter, SubmitResponse, SubmitResult

log = structlog.get_logger()


class ApiSubmitter(BaseSubmitter):
    """Submits applications via ATS REST APIs."""

    async def submit(
        self,
        apply_url: str,
        field_data: dict[str, Any],
        resume_path: Optional[Path] = None,
    ) -> SubmitResponse:
        request_data = {k: v for k, v in field_data.items() if k != "resume_file"}

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                if resume_path and resume_path.exists():
                    # Multipart form submission with file
                    files = {"resume": (resume_path.name, resume_path.read_bytes(), "application/pdf")}
                    response = await client.post(apply_url, data=field_data, files=files)
                else:
                    response = await client.post(apply_url, json=field_data)

                response_data = {}
                try:
                    response_data = response.json()
                except Exception:
                    response_data = {"raw": response.text[:500]}

                if response.status_code in (200, 201, 202):
                    log.info("api_submit.success", url=apply_url, status=response.status_code)
                    return SubmitResponse(
                        result=SubmitResult.SUBMITTED,
                        submit_method="api",
                        request_data=request_data,
                        response_data=response_data,
                    )
                elif response.status_code in (409, 422):
                    # Already applied or validation error
                    return SubmitResponse(
                        result=SubmitResult.NEEDS_REVIEW,
                        submit_method="api",
                        request_data=request_data,
                        response_data=response_data,
                        error_message=f"API returned {response.status_code}: {response.text[:200]}",
                    )
                else:
                    log.warning("api_submit.error", url=apply_url, status=response.status_code)
                    return SubmitResponse(
                        result=SubmitResult.FAILED,
                        submit_method="api",
                        request_data=request_data,
                        response_data=response_data,
                        error_message=f"API error {response.status_code}",
                    )

        except Exception as e:
            log.error("api_submit.exception", url=apply_url, error=str(e))
            return SubmitResponse(
                result=SubmitResult.FAILED,
                submit_method="api",
                request_data=request_data,
                response_data={},
                error_message=str(e),
            )
