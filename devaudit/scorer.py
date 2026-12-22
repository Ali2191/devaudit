"""Turns check results into a score, a grade and a score per category."""

from __future__ import annotations

from devaudit.models import CheckResult

CATEGORIES = ["Structure", "Security", "Quality", "Testing", "Docs"]
GRADES = [(90, "A"), (75, "B"), (60, "C"), (40, "D"), (0, "F")]


def total_score(checks: list[CheckResult]) -> int:
    """Start at 100 and take off what each failed check costs."""
    return max(0, 100 + sum(check.score_impact for check in checks))


def grade_for(score: int) -> str:
    return next(grade for lowest, grade in GRADES if score >= lowest)


def category_scores(checks: list[CheckResult]) -> dict[str, int | None]:
    """How much of each category's points are left, out of 100. None when the category was skipped."""
    scores: dict[str, int | None] = {}
    for category in CATEGORIES:
        mine = [check for check in checks if check.category == category]
        possible = sum(check.max_points for check in mine)
        lost = -sum(check.score_impact for check in mine)
        scores[category] = round(100 * (possible - lost) / possible) if possible else None
    return scores
