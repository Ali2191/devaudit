"""scorer.py — Calculates final score, grade, and per-category scores."""
from __future__ import annotations

CATEGORY_MAP = {
    "structure": "Structure",
    "secrets": "Security",
    "imports": "Quality",
    "naming": "Quality",
    "tests": "Testing",
    "readme": "Docs",
}

GRADE_THRESHOLDS = [
    (90, "A"),
    (75, "B"),
    (60, "C"),
    (40, "D"),
    (0,  "F"),
]


def calculate_score(checks: list) -> int:
    """Start at 100, deduct score_impact for each failed check. Clamp 0–100."""
    score = 100
    for check in checks:
        if not check.passed:
            score += check.score_impact  # score_impact is negative for deductions
    return max(0, min(100, score))


def calculate_grade(score: int) -> str:
    """Return letter grade for a given score."""
    for threshold, grade in GRADE_THRESHOLDS:
        if score >= threshold:
            return grade
    return "F"


def calculate_category_scores(checks: list) -> dict[str, int]:
    """Return per-category scores as a dict."""
    category_deductions: dict[str, int] = {
        "Structure": 0,
        "Security": 0,
        "Quality": 0,
        "Testing": 0,
        "Docs": 0,
    }
    category_max: dict[str, int] = {k: 0 for k in category_deductions}

    for check in checks:
        cat = check.category
        if cat not in category_deductions:
            continue
        category_max[cat] += abs(check.score_impact)
        if not check.passed:
            category_deductions[cat] += abs(check.score_impact)

    result: dict[str, int] = {}
    for cat in category_deductions:
        if category_max[cat] == 0:
            result[cat] = 100
        else:
            raw = 100 - int((category_deductions[cat] / category_max[cat]) * 100)
            result[cat] = max(0, min(100, raw))
    return result
