"""
Adzuna job board adapter.
API: GET api.adzuna.com/v1/api/jobs/{country}/search/{page}
Policy: MANUAL_ONLY (aggregator — queue only, never auto-submit)
"""

from __future__ import annotations

import structlog
import httpx

from jobagent.config import get_settings
from jobagent.models import SourcePolicy
from jobagent.sources.base import BaseSourceAdapter, RawJob

log = structlog.get_logger()

ADZUNA_BASE = "https://api.adzuna.com/v1/api/jobs"


class AdzunaAdapter(BaseSourceAdapter):
    source_name = "adzuna"
    source_policy = SourcePolicy.MANUAL_ONLY  # Aggregator — NEVER auto-submit

    async def fetch_jobs(
        self,
        board_token: str,  # not used for Adzuna — uses global search
        keywords: list[str] | None = None,
        location: str | None = None,
    ) -> list[RawJob]:
        settings = get_settings()
        if not settings.adzuna_app_id or not settings.adzuna_app_key:
            log.warning("adzuna.no_credentials")
            return []

        country = settings.adzuna_country
        what = " OR ".join(keywords) if keywords else ""
        where = location or ""

        jobs: list[RawJob] = []
        for page in range(1, 4):  # Fetch up to 3 pages (50 results/page = 150 max)
            url = f"{ADZUNA_BASE}/{country}/search/{page}"
            params = {
                "app_id": settings.adzuna_app_id,
                "app_key": settings.adzuna_app_key,
                "results_per_page": 50,
                "what": what,
                "where": where,
                "sort_by": "date",
            }

            async with httpx.AsyncClient(timeout=30) as client:
                try:
                    resp = await client.get(url, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                except httpx.HTTPStatusError as e:
                    log.warning("adzuna.fetch_error", page=page, status=e.response.status_code)
                    break
                except Exception as e:
                    log.warning("adzuna.fetch_error", page=page, error=str(e))
                    break

            results = data.get("results", [])
            if not results:
                break

            for item in results:
                company_data = item.get("company", {})
                company = company_data.get("display_name", "Unknown") if isinstance(company_data, dict) else str(company_data)
                loc_data = item.get("location", {})
                loc_name = loc_data.get("display_name", "") if isinstance(loc_data, dict) else ""
                is_remote = "remote" in (item.get("title", "") + loc_name).lower()

                job_id = str(item.get("id", ""))
                raw = RawJob(
                    source="adzuna",
                    source_job_id=job_id,
                    source_policy=SourcePolicy.MANUAL_ONLY,  # Always MANUAL_ONLY
                    company=company,
                    title=item.get("title", ""),
                    location=loc_name,
                    remote=is_remote,
                    description=item.get("description", ""),
                    requirements=[],
                    apply_url=item.get("redirect_url", ""),
                    api_apply_url="",  # No API submit for Adzuna
                    compensation={
                        "min": item.get("salary_min"),
                        "max": item.get("salary_max"),
                        "currency": "GBP" if country == "gb" else "USD",
                    },
                    posted_at=item.get("created"),
                )
                jobs.append(raw)

        log.info("adzuna.fetched", count=len(jobs))
        return jobs
