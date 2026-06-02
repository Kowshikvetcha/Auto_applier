"""
Ashby job board adapter.
API: POST api.ashbyhq.com/posting-api/job-board/{board}
Policy: AUTO_SUBMIT
"""

from __future__ import annotations

import structlog
import httpx

from jobagent.models import SourcePolicy
from jobagent.sources.base import BaseSourceAdapter, RawJob

log = structlog.get_logger()

ASHBY_BASE = "https://api.ashbyhq.com/posting-api/job-board"


class AshbyAdapter(BaseSourceAdapter):
    source_name = "ashby"
    source_policy = SourcePolicy.AUTO_SUBMIT

    async def fetch_jobs(
        self,
        board_token: str,
        keywords: list[str] | None = None,
        location: str | None = None,
    ) -> list[RawJob]:
        url = f"{ASHBY_BASE}/{board_token}"

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.post(url, json={})
                resp.raise_for_status()
                data = resp.json()
            except httpx.HTTPStatusError as e:
                log.warning("ashby.fetch_error", token=board_token, status=e.response.status_code)
                return []
            except Exception as e:
                log.warning("ashby.fetch_error", token=board_token, error=str(e))
                return []

        jobs = []
        for item in data.get("jobPostings", []):
            title = item.get("title", "")
            if keywords and not any(kw.lower() in title.lower() for kw in keywords):
                continue

            loc_name = item.get("locationName", "")
            is_remote = item.get("isRemote", False) or "remote" in loc_name.lower()

            if location and not is_remote and location.lower() not in loc_name.lower():
                continue

            company = data.get("organization", {}).get("name", board_token.title())
            job_id = item.get("id", "")
            apply_url = item.get("externalLink", f"https://jobs.ashbyhq.com/{board_token}/{job_id}")
            api_apply_url = f"https://api.ashbyhq.com/posting-api/job-board/{board_token}/apply"

            raw = RawJob(
                source="ashby",
                source_job_id=job_id,
                source_policy=SourcePolicy.AUTO_SUBMIT,
                company=company,
                title=title,
                location=loc_name,
                remote=is_remote,
                description=item.get("descriptionHtml", item.get("descriptionPlain", "")),
                requirements=[],
                apply_url=apply_url,
                api_apply_url=api_apply_url,
                posted_at=item.get("publishedAt"),
            )
            jobs.append(raw)

        log.info("ashby.fetched", token=board_token, count=len(jobs))
        return jobs
