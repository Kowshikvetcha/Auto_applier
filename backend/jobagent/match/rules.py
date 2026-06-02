"""
Hard rule filters applied before semantic ranking.
"""

from __future__ import annotations

from jobagent.models import Job


def passes_hard_filters(job: Job, search_prefs: dict) -> tuple[bool, str]:
    """
    Check if a job passes hard rule filters.
    Returns (passes, reason_if_filtered).
    """
    titles: list[str] = search_prefs.get("titles", [])
    exclude_titles: list[str] = search_prefs.get("exclude_titles", [])
    locations: list[str] = search_prefs.get("locations", [])
    remote_only: bool = search_prefs.get("remote_only", False)

    title_lower = job.title.lower()
    loc_lower = job.location.lower()

    # Title inclusion check (if titles specified)
    if titles:
        if not any(t.lower() in title_lower for t in titles):
            return False, f"Title '{job.title}' not in target titles"

    # Title exclusion check
    for excl in exclude_titles:
        if excl.lower() in title_lower:
            return False, f"Title '{job.title}' matches exclusion '{excl}'"

    # Remote only check
    if remote_only and not job.remote:
        return False, "Job is not remote and remote_only is set"

    # Location check (if not remote and locations specified)
    if locations and not job.remote:
        if not any(loc.lower() in loc_lower for loc in locations):
            return False, f"Location '{job.location}' not in target locations"

    return True, ""
