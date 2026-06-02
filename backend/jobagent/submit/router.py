"""
Submission router — determines which submitter to use for a job.
CRITICAL: structurally impossible to auto-submit a MANUAL_ONLY source.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import structlog

from jobagent.models import Application, ApplicationStatus, Job, JobStatus, SourcePolicy
from jobagent.submit.api_submitter import ApiSubmitter
from jobagent.submit.base import SubmitResult
from jobagent.submit.browser_submitter import BrowserSubmitter
from jobagent.submit.queue_submitter import QueueSubmitter

log = structlog.get_logger()

MAX_ATTEMPTS = 3


async def route_and_submit(
    job: Job,
    application: Application,
    field_data: dict[str, Any],
    submission_mode: str,  # "auto" | "review"
    resume_path: Optional[Path] = None,
    dry_run: bool = False,
) -> Application:
    """
    Route the job to the appropriate submitter and update the application.
    Returns the updated application.

    Routing logic:
    1. MANUAL_ONLY sources → ALWAYS queue (never auto-submit)
    2. review mode → queue
    3. dry_run → queue
    4. auto mode + AUTO_SUBMIT source:
       a. API submit if api_apply_url available
       b. Browser submit as fallback
    5. CAPTCHA / failure → NEEDS_REVIEW (after max_attempts)
    """
    # ── Guard: MANUAL_ONLY sources NEVER auto-submit ──────────────────────
    if job.source_policy == SourcePolicy.MANUAL_ONLY:
        submitter = QueueSubmitter(reason="Source policy is MANUAL_ONLY — queued for review")
        response = await submitter.submit(job.apply_url, field_data, resume_path)
    elif submission_mode != "auto" or dry_run:
        reason = "Dry run" if dry_run else "User set review mode"
        submitter = QueueSubmitter(reason=reason)
        response = await submitter.submit(job.apply_url, field_data, resume_path)
    else:
        # Auto mode + AUTO_SUBMIT source
        apply_url = job.api_apply_url or job.apply_url
        use_api = bool(job.api_apply_url)

        if use_api:
            submitter = ApiSubmitter()
            response = await submitter.submit(apply_url, field_data, resume_path)
        else:
            submitter = BrowserSubmitter()
            response = await submitter.submit(apply_url, field_data, resume_path)

        # Handle retry logic
        if response.result == SubmitResult.FAILED:
            application.attempts += 1
            if application.attempts < MAX_ATTEMPTS:
                # Will be retried on next run
                application.status = ApplicationStatus.PENDING
                application.error_message = response.error_message
                log.info("submit.retry_scheduled", job_id=job.id, attempts=application.attempts)
                return application
            else:
                # Max attempts exhausted — send to review queue
                response.result = SubmitResult.NEEDS_REVIEW
                response.error_message = f"Max attempts ({MAX_ATTEMPTS}) exhausted: {response.error_message}"

        elif response.result == SubmitResult.CAPTCHA:
            response.result = SubmitResult.NEEDS_REVIEW
            response.error_message = "CAPTCHA required — manual review needed"

    # ── Update application record ─────────────────────────────────────────
    application.submit_method = response.submit_method
    application.request_data = response.request_data
    application.response_data = response.response_data
    application.error_message = response.error_message

    if response.result == SubmitResult.SUBMITTED:
        from datetime import datetime, timezone
        application.status = ApplicationStatus.SUBMITTED
        application.submitted_at = datetime.now(timezone.utc)
    elif response.result == SubmitResult.NEEDS_REVIEW:
        application.status = ApplicationStatus.NEEDS_REVIEW
    else:
        application.status = ApplicationStatus.FAILED

    if response.screenshot_path:
        # Store screenshot path as string (will be converted to FileRecord separately)
        application.screenshot_file_id = str(response.screenshot_path)

    log.info(
        "submit.routed",
        job_id=job.id,
        result=response.result,
        method=response.submit_method,
    )
    return application
