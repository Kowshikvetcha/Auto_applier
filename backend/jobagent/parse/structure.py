"""
LLM-based resume structuring: raw text → Profile object.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel

from jobagent.llm import get_llm_client


# ─── LLM Response Schema ──────────────────────────────────────────────────────

class ContactInfo(BaseModel):
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    website: str = ""


class ExperienceEntry(BaseModel):
    company: str
    title: str
    start_date: str = ""  # e.g. "2021-03"
    end_date: str = ""    # "" means present
    location: str = ""
    remote: bool = False
    bullets: list[str] = []


class EducationEntry(BaseModel):
    institution: str
    degree: str
    field: str = ""
    start_date: str = ""
    end_date: str = ""
    gpa: str = ""


class CertificationEntry(BaseModel):
    name: str
    issuer: str = ""
    date: str = ""


class ParsedProfile(BaseModel):
    full_name: str = ""
    contact: ContactInfo = ContactInfo()
    summary: str = ""
    skills: list[str] = []
    experience: list[ExperienceEntry] = []
    education: list[EducationEntry] = []
    certifications: list[CertificationEntry] = []


# ─── Structuring ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a resume parsing assistant. Extract structured information from the provided resume text. 

Rules:
- Extract ONLY information that is explicitly present in the text
- Do NOT infer, guess, or fabricate any information
- For dates, use ISO format where possible (YYYY-MM or YYYY)
- Skills should be individual technologies, languages, frameworks, tools (not soft skills unless prominent)
- For experience bullets, preserve the candidate's own phrasing
"""


async def structure_resume(raw_text: str) -> ParsedProfile:
    """Use LLM to extract structured profile from raw resume text."""
    client = get_llm_client()
    return await client.structured(
        messages=[
            {
                "role": "user",
                "content": f"Parse this resume:\n\n{raw_text[:8000]}",  # truncate to avoid token limits
            }
        ],
        schema=ParsedProfile,
        system=SYSTEM_PROMPT,
    )


def parsed_profile_to_dict(parsed: ParsedProfile) -> dict[str, Any]:
    """Convert ParsedProfile to the format stored in Profile model."""
    return {
        "full_name": parsed.full_name,
        "contact": parsed.contact.model_dump(),
        "summary": parsed.summary,
        "skills": parsed.skills,
        "experience": [e.model_dump() for e in parsed.experience],
        "education": [e.model_dump() for e in parsed.education],
        "certifications": [c.model_dump() for c in parsed.certifications],
    }
