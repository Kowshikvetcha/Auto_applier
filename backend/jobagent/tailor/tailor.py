"""
LLM-based resume tailoring.
Profile + Job → TailoredResume JSON + cover letter + screening answers.
NEVER invents employers, titles, dates, degrees, or skills.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from pydantic import BaseModel

from jobagent.llm import get_llm_client
from jobagent.models import Job, Profile


# ─── Output Schemas ──────────────────────────────────────────────────────────

class TailoredExperience(BaseModel):
    company: str
    title: str
    start_date: str = ""
    end_date: str = ""
    location: str = ""
    remote: bool = False
    bullets: list[str] = []


class TailoredProfile(BaseModel):
    full_name: str
    contact: dict[str, str] = {}
    summary: str
    skills: list[str]
    experience: list[TailoredExperience]
    education: list[dict[str, Any]] = []
    certifications: list[dict[str, Any]] = []


class ScreeningAnswers(BaseModel):
    answers: dict[str, str] = {}  # field_name → answer


class TailoringResult(BaseModel):
    tailored_profile: TailoredProfile
    cover_letter: str
    screening_answers: ScreeningAnswers


# ─── Prompt ──────────────────────────────────────────────────────────────────

TAILORING_SYSTEM = """You are a professional resume writer. Your job is to tailor a candidate's resume for a specific job posting.

CRITICAL RULES — violation is never acceptable:
1. You may ONLY use information that exists in the candidate's profile. 
2. NEVER invent employers, job titles, dates, degrees, institutions, or skills.
3. NEVER add skills the candidate doesn't have.
4. You MAY: reorder bullet points, reweight emphasis, rephrase existing content, highlight relevant experience.
5. The cover letter must be honest and based only on real profile data.
6. For screening answers, only answer questions the profile data supports.

Write in a professional, compelling style. Be specific and achievement-oriented."""


async def tailor_resume(
    profile: Profile,
    job: Job,
    standard_answers: dict,
) -> TailoringResult:
    """Tailor a resume for a specific job."""
    client = get_llm_client()

    profile_json = {
        "full_name": profile.full_name,
        "contact": profile.contact,
        "summary": profile.summary,
        "skills": profile.skills,
        "experience": profile.experience,
        "education": profile.education,
        "certifications": profile.certifications,
    }

    messages = [
        {
            "role": "user",
            "content": f"""Please tailor this resume for the following job:

## Job Details
Company: {job.company}
Title: {job.title}
Location: {job.location}
Description:
{job.description[:4000]}

## Candidate Profile
{json.dumps(profile_json, indent=2)[:4000]}

## Standard Application Answers Available
{json.dumps(standard_answers, indent=2)}

Please create:
1. A tailored version of the profile (same employers/titles/dates — just reordered/rephrased)
2. A cover letter (3-4 paragraphs, specific and compelling)  
3. Screening answers for any questions in the job description""",
        }
    ]

    result = await client.structured(
        messages=messages,
        schema=TailoringResult,
        system=TAILORING_SYSTEM,
        max_tokens=4096,
    )
    return result
