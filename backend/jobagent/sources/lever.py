"""
Lever job board adapter.
API: GET api.lever.co/v0/postings/{company}?mode=json
Policy: AUTO_SUBMIT
"""

from __future__ import annotations

import structlog
import httpx

from jobagent.models import SourcePolicy
from jobagent.sources.base import BaseSourceAdapter, RawJob

log = structlog.get_logger()

LEVER_BASE = "https://api.lever.co/v0/postings"


class LeverAdapter(BaseSourceAdapter):
    source_name = "lever"
    source_policy = SourcePolicy.AUTO_SUBMIT

    async def fetch_jobs(
        self,
        board_token: str,
        keywords: list[str] | None = None,
        location: str | None = None,
    ) -> list[RawJob]:
        url = f"{LEVER_BASE}/{board_token}"
        params: dict = {"mode": "json", "limit": 100}

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                items = resp.json()
            except httpx.HTTPStatusError as e:
                log.warning("lever.fetch_error", token=board_token, status=e.response.status_code)
                return []
            except Exception as e:
                log.warning("lever.fetch_error", token=board_token, error=str(e))
                return []

        jobs = []
        for item in items:
            title = item.get("text", "")
            if keywords and not any(kw.lower() in title.lower() for kw in keywords):
                continue

            categories = item.get("categories", {})
            loc_name = categories.get("location", "")
            is_remote = "remote" in loc_name.lower() or categories.get("commitment", "").lower() == "remote"

            if location and not is_remote and location.lower() not in loc_name.lower():
                continue

            company = board_token.replace("-", " ").title()
            job_id = item.get("id", "")
            apply_url = item.get("hostedUrl", f"https://jobs.lever.co/{board_token}/{job_id}")
            api_apply_url = f"https://api.lever.co/v0/postings/{board_token}/{job_id}/apply"

            # Build description from lists
            description_parts = []
            for section in item.get("lists", []):
                description_parts.append(section.get("text", ""))
                for li in section.get("content", "").split("<li>"):
                    clean = li.replace("</li>", "").strip()
                    if clean:
                        description_parts.append(f"- {clean}")
            description = item.get("descriptionPlain", "") or "\n".join(description_parts)

            raw = RawJob(
                source="lever",
                source_job_id=job_id,
                source_policy=SourcePolicy.AUTO_SUBMIT,
                company=company,
                title=title,
                location=loc_name,
                remote=is_remote,
                description=description,
                requirements=[],
                apply_url=apply_url,
                api_apply_url=api_apply_url,
                posted_at=None,
            )
            jobs.append(raw)

        log.info("lever.fetched", token=board_token, count=len(jobs))
        return jobs
