"""
Source adapter registry and company-name → ATS board resolution.
"""

from __future__ import annotations

from typing import Optional

from jobagent.sources.base import BaseSourceAdapter
from jobagent.sources.greenhouse import GreenhouseAdapter
from jobagent.sources.lever import LeverAdapter
from jobagent.sources.ashby import AshbyAdapter
from jobagent.sources.adzuna import AdzunaAdapter


# Registry of available adapters
ADAPTERS: dict[str, BaseSourceAdapter] = {
    "greenhouse": GreenhouseAdapter(),
    "lever": LeverAdapter(),
    "ashby": AshbyAdapter(),
    "adzuna": AdzunaAdapter(),
}


def get_adapter(source_name: str) -> Optional[BaseSourceAdapter]:
    return ADAPTERS.get(source_name)


# ─── Company Name → ATS Board Resolution ──────────────────────────────────────
# Small lookup table. Unknown companies fall back to direct board_token entry.
# This table maps company slugs to (source, board_token).
# Operators/users can extend this via the Settings UI (manual board entry).

KNOWN_COMPANIES: dict[str, tuple[str, str]] = {
    # Format: "company name slug": ("source", "board_token")
    "stripe": ("greenhouse", "stripe"),
    "airbnb": ("greenhouse", "airbnb"),
    "shopify": ("greenhouse", "shopify"),
    "figma": ("greenhouse", "figma"),
    "notion": ("greenhouse", "notion"),
    "linear": ("ashby", "linear"),
    "vercel": ("greenhouse", "vercel"),
    "discord": ("greenhouse", "discord"),
    "dropbox": ("greenhouse", "dropbox"),
    "lyft": ("greenhouse", "lyft"),
    "palantir": ("lever", "palantir"),
    "hashicorp": ("greenhouse", "hashicorp"),
    "mongodb": ("greenhouse", "mongodb"),
    "elastic": ("greenhouse", "elastic"),
    "twilio": ("greenhouse", "twilio"),
    "datadog": ("greenhouse", "datadog"),
    "confluent": ("greenhouse", "confluent"),
    "snowflake": ("greenhouse", "snowflake"),
    "databricks": ("greenhouse", "databricks"),
    "anthropic": ("ashby", "anthropic"),
    "openai": ("greenhouse", "openai"),
}


def resolve_company(company_name: str) -> Optional[tuple[str, str]]:
    """
    Resolve a company name to (source, board_token).
    Returns None if unknown — user will need to enter board token manually.
    """
    slug = company_name.lower().strip().replace(" ", "").replace("-", "").replace("_", "")
    # Try exact slug
    if slug in KNOWN_COMPANIES:
        return KNOWN_COMPANIES[slug]
    # Try partial match
    for key, val in KNOWN_COMPANIES.items():
        if slug in key or key in slug:
            return val
    return None


def resolve_company_for_ui(company_name: str) -> dict:
    """Return resolution result for the frontend UI."""
    result = resolve_company(company_name)
    if result:
        source, token = result
        return {"found": True, "source": source, "board_token": token, "company": company_name}
    return {"found": False, "source": None, "board_token": None, "company": company_name}
