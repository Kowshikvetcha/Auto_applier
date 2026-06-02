"""
Field mapping utilities — maps our canonical field names to ATS-specific names.
"""

from __future__ import annotations

from typing import Any

# ─── Canonical field names ─────────────────────────────────────────────────
# These are the standard field names we use internally.
# Each ATS may use different field names.

CANONICAL_FIELDS = {
    "first_name",
    "last_name",
    "email",
    "phone",
    "location",
    "linkedin_url",
    "github_url",
    "website_url",
    "resume_file",
    "cover_letter",
    "work_authorization",
    "needs_sponsorship",
    "salary_expectation",
    "notice_period",
    "willing_to_relocate",
}

# ─── ATS Field Maps ────────────────────────────────────────────────────────

GREENHOUSE_FIELD_MAP = {
    "first_name": "first_name",
    "last_name": "last_name",
    "email": "email",
    "phone": "phone",
    "location": "location",
    "linkedin_url": "question[linkedin_profile]",
    "github_url": "question[github_profile]",
    "resume_file": "resume",
    "cover_letter": "cover_letter",
    "work_authorization": "question[authorized_to_work]",
    "needs_sponsorship": "question[require_sponsorship]",
}

LEVER_FIELD_MAP = {
    "first_name": "name",
    "last_name": "name",
    "email": "email",
    "phone": "phone",
    "location": "location",
    "linkedin_url": "urls[LinkedIn]",
    "github_url": "urls[GitHub]",
    "resume_file": "resume",
    "cover_letter": "comments",
}

ASHBY_FIELD_MAP = {
    "first_name": "firstName",
    "last_name": "lastName",
    "email": "email",
    "phone": "phone",
    "location": "location",
    "linkedin_url": "linkedInUrl",
    "github_url": "githubUrl",
    "resume_file": "resume",
    "cover_letter": "coverLetter",
    "work_authorization": "_workAuthorization",
    "needs_sponsorship": "_requiresSponsorship",
}

SOURCE_FIELD_MAPS = {
    "greenhouse": GREENHOUSE_FIELD_MAP,
    "lever": LEVER_FIELD_MAP,
    "ashby": ASHBY_FIELD_MAP,
}


def map_fields(source: str, canonical_data: dict[str, Any]) -> dict[str, Any]:
    """Map canonical field names to source-specific field names."""
    field_map = SOURCE_FIELD_MAPS.get(source, {})
    mapped = {}
    for canon_key, value in canonical_data.items():
        ats_key = field_map.get(canon_key, canon_key)
        mapped[ats_key] = value
    return mapped


def build_canonical_fields(
    profile: dict,
    cover_letter: str,
    standard_answers: dict,
    screening_answers: dict,
) -> dict[str, Any]:
    """Build canonical field data from profile and answers."""
    contact = profile.get("contact", {})
    full_name = profile.get("full_name", "")
    name_parts = full_name.split(" ", 1)
    first_name = name_parts[0] if name_parts else ""
    last_name = name_parts[1] if len(name_parts) > 1 else ""

    fields: dict[str, Any] = {
        "first_name": first_name,
        "last_name": last_name,
        "email": contact.get("email", ""),
        "phone": contact.get("phone", ""),
        "location": contact.get("location", ""),
        "linkedin_url": contact.get("linkedin", ""),
        "github_url": contact.get("github", ""),
        "website_url": contact.get("website", ""),
        "cover_letter": cover_letter,
        "work_authorization": standard_answers.get("work_authorization", ""),
        "needs_sponsorship": standard_answers.get("needs_sponsorship", False),
        "salary_expectation": standard_answers.get("salary_expectation", ""),
        "notice_period": standard_answers.get("notice_period_days", 0),
        "willing_to_relocate": standard_answers.get("willing_to_relocate", False),
    }
    # Merge screening answers
    fields.update(screening_answers)
    return fields
