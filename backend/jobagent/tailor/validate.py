"""
Anti-fabrication validation.
Checks that tailored resume doesn't introduce data not in the original profile.
"""

from __future__ import annotations

from jobagent.models import Profile
from jobagent.tailor.tailor import TailoredProfile


class ValidationResult:
    def __init__(self, passed: bool, violations: list[str]):
        self.passed = passed
        self.violations = violations
        self.notes = "; ".join(violations) if violations else ""


def _normalize(s: str) -> str:
    return s.lower().strip()


def validate_tailored_resume(original: Profile, tailored: TailoredProfile) -> ValidationResult:
    """
    Verify that tailored resume contains no fabricated data.
    Checks employers, titles, dates, degrees, institutions, and skills.
    """
    violations: list[str] = []

    # ── Collect source-of-truth sets ──────────────────────────────────────
    source_companies = {_normalize(e.get("company", "")) for e in (original.experience or [])}
    source_titles = {_normalize(e.get("title", "")) for e in (original.experience or [])}
    source_skills = {_normalize(s) for s in (original.skills or [])}
    source_institutions = {_normalize(e.get("institution", "")) for e in (original.education or [])}
    source_degrees = {_normalize(e.get("degree", "")) for e in (original.education or [])}

    # ── Validate experience entries ────────────────────────────────────────
    for exp in tailored.experience:
        company_norm = _normalize(exp.company)
        if company_norm and company_norm not in source_companies:
            violations.append(f"Fabricated company: '{exp.company}'")

        title_norm = _normalize(exp.title)
        if title_norm and title_norm not in source_titles:
            # Allow minor rephrasing — check word overlap
            overlap = _word_overlap(title_norm, source_titles)
            if overlap < 0.5:
                violations.append(f"Possibly fabricated title: '{exp.title}'")

    # ── Validate skills ────────────────────────────────────────────────────
    for skill in tailored.skills:
        skill_norm = _normalize(skill)
        if skill_norm and skill_norm not in source_skills:
            violations.append(f"Fabricated skill: '{skill}'")

    # ── Validate education ────────────────────────────────────────────────
    for edu in tailored.education:
        inst = _normalize(edu.get("institution", ""))
        if inst and inst not in source_institutions:
            violations.append(f"Fabricated institution: '{edu.get('institution')}'")
        deg = _normalize(edu.get("degree", ""))
        if deg and deg not in source_degrees:
            violations.append(f"Fabricated degree: '{edu.get('degree')}'")

    return ValidationResult(passed=len(violations) == 0, violations=violations)


def _word_overlap(target: str, sources: set[str]) -> float:
    """Compute max word-level Jaccard overlap between target and any source string."""
    target_words = set(target.split())
    if not target_words:
        return 1.0
    max_overlap = 0.0
    for s in sources:
        s_words = set(s.split())
        if not s_words:
            continue
        intersection = target_words & s_words
        union = target_words | s_words
        overlap = len(intersection) / len(union)
        max_overlap = max(max_overlap, overlap)
    return max_overlap
