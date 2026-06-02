"""
Weighted semantic scoring for job matching.
Score = w_sem * semantic + w_skill * skill + w_title * title + w_recency * recency
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Optional

from jobagent.embeddings import get_embedding_client
from jobagent.models import Job, MatchResult, Profile


DEFAULT_WEIGHTS = {
    "semantic": 0.5,
    "skill": 0.25,
    "title": 0.15,
    "recency": 0.10,
}


def _skill_score(profile_skills: list[str], job_text: str) -> tuple[float, list[str], list[str]]:
    """Compute skill match fraction and return matched/missing skills."""
    if not profile_skills:
        return 0.5, [], []  # no data → neutral

    job_lower = job_text.lower()
    matched = [s for s in profile_skills if s.lower() in job_lower]
    # Try to extract required skills from JD (simple heuristic)
    required_keywords = {"required", "must have", "must-have", "essential"}
    lines = job_lower.split("\n")
    required_lines = [l for l in lines if any(k in l for k in required_keywords)]
    required_text = " ".join(required_lines) if required_lines else job_lower

    missing = [s for s in profile_skills if s.lower() not in required_text][:10]

    score = len(matched) / len(profile_skills) if profile_skills else 0.5
    return min(score, 1.0), matched, missing


def _title_score(profile_experience: list[dict], job_title: str) -> float:
    """Score based on how many past titles match the target job title."""
    if not profile_experience:
        return 0.5
    job_words = set(job_title.lower().split())
    scores = []
    for exp in profile_experience:
        exp_title = exp.get("title", "").lower()
        exp_words = set(exp_title.split())
        if not exp_words:
            continue
        overlap = len(job_words & exp_words) / max(len(job_words), 1)
        scores.append(overlap)
    return max(scores) if scores else 0.0


def _recency_score(posted_at: Optional[datetime]) -> float:
    """Score based on how recently the job was posted."""
    if not posted_at:
        return 0.5  # unknown → neutral
    now = datetime.now(timezone.utc)
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    days_old = (now - posted_at).days
    # Decay: full score for <7 days, 0 at 60+ days
    return max(0.0, 1.0 - days_old / 60.0)


async def score_job(
    job: Job,
    profile: Profile,
    match_prefs: dict,
) -> MatchResult:
    """Score a single job against the user's profile and return a MatchResult."""
    weights = match_prefs.get("weights", DEFAULT_WEIGHTS)

    emb_client = get_embedding_client()

    # Build profile text for semantic comparison
    profile_text = f"{profile.summary}\n" + "\n".join(
        f"{e.get('title', '')} at {e.get('company', '')}: " + " ".join(e.get("bullets", []))
        for e in (profile.experience or [])
    )
    job_text = f"{job.title}\n{job.description}"

    # Semantic similarity
    try:
        [profile_vec, job_vec] = await emb_client.embed([profile_text[:2000], job_text[:2000]])
        semantic = emb_client.cosine_similarity(profile_vec, job_vec)
        # Normalize: cosine similarity is [-1,1], remap to [0,1]
        semantic = (semantic + 1) / 2
    except Exception:
        semantic = 0.5

    # Skill score
    skill, matched_skills, missing_skills = _skill_score(profile.skills or [], job.description)

    # Title score
    title = _title_score(profile.experience or [], job.title)

    # Recency score
    recency = _recency_score(job.posted_at)

    # Weighted total
    w_sem = weights.get("semantic", DEFAULT_WEIGHTS["semantic"])
    w_skill = weights.get("skill", DEFAULT_WEIGHTS["skill"])
    w_title = weights.get("title", DEFAULT_WEIGHTS["title"])
    w_recency = weights.get("recency", DEFAULT_WEIGHTS["recency"])

    total = w_sem * semantic + w_skill * skill + w_title * title + w_recency * recency

    # Build match reasons
    reasons = []
    if semantic > 0.7:
        reasons.append("Strong profile-JD semantic match")
    if skill > 0.6:
        reasons.append(f"Matches {len(matched_skills)} of your skills")
    if title > 0.5:
        reasons.append("Similar to your past roles")
    if recency > 0.8:
        reasons.append("Freshly posted")

    return MatchResult(
        job_id=job.id,
        user_id=job.user_id,
        total_score=round(total, 4),
        semantic_score=round(semantic, 4),
        skill_score=round(skill, 4),
        title_score=round(title, 4),
        recency_score=round(recency, 4),
        matched_skills=matched_skills[:20],
        missing_skills=missing_skills[:10],
        match_reasons=reasons,
    )
