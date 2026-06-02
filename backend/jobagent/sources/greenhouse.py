"""
Greenhouse job board adapter.
API: GET boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true
Policy: AUTO_SUBMIT
"""

from __future__ import annotations

import structlog
import httpx

from jobagent.models import SourcePolicy
from jobagent.sources.base import BaseSourceAdapter, RawJob

log = structlog.get_logger()

GREENHOUSE_BASE = "https://boards-api.greenhouse.io/v1/boards"


class GreenhouseAdapter(BaseSourceAdapter):
    source_name = "greenhouse"
    source_policy = SourcePolicy.AUTO_SUBMIT

    async def fetch_jobs(
        self,
        board_token: str,
        keywords: list[str] | None = None,
        location: str | None = None,
    ) -> list[RawJob]:
        url = f"{GREENHOUSE_BASE}/{board_token}/jobs"
        params = {"content": "true"}

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
            except httpx.HTTPStatusError as e:
                log.warning("greenhouse.fetch_error", token=board_token, status=e.response.status_code)
                return []
            except Exception as e:
                log.warning("greenhouse.fetch_error", token=board_token, error=str(e))
                return []

        jobs = []
        for item in data.get("jobs", []):
            # Filter by keywords if provided
            title = item.get("title", "")
            if keywords and not any(kw.lower() in title.lower() for kw in keywords):
                continue

            # Extract location
            loc_data = item.get("location", {})
            loc_name = loc_data.get("name", "") if isinstance(loc_data, dict) else str(loc_data)
            is_remote = "remote" in loc_name.lower()

            # Filter by location
            if location and not is_remote and location.lower() not in loc_name.lower():
                continue

            # Get company from board token (Greenhouse doesn't return it in job list)
            company = board_token.replace("-", " ").title()

            # Build apply URL
            job_id = str(item.get("id", ""))
            apply_url = item.get("absolute_url", f"https://boards.greenhouse.io/{board_token}/jobs/{job_id}")
            # Greenhouse API submit endpoint
            api_apply_url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs/{job_id}"

            raw = RawJob(
                source="greenhouse",
                source_job_id=job_id,
                source_policy=SourcePolicy.AUTO_SUBMIT,
                company=company,
                title=title,
                location=loc_name,
                remote=is_remote,
                description=item.get("content", ""),
                requirements=[],
                apply_url=apply_url,
                api_apply_url=api_apply_url,
                posted_at=item.get("updated_at"),
            )
            jobs.append(raw)

        log.info("greenhouse.fetched", token=board_token, count=len(jobs))
        return jobs
