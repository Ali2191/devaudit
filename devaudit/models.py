"""The result types. This module imports nothing from the rest of the package."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CheckResult:
    """The result of one check. `max_points` is what the check can cost, `score_impact` what it did cost (0 or less)."""

    check_id: str
    category: str
    severity: str  # critical, warning or info
    passed: bool
    title: str
    message: str
    suggestion: str = ""
    file_path: str | None = None  # relative to the project, with forward slashes
    line_number: int | None = None
    score_impact: int = 0
    max_points: int = 0


@dataclass
class AuditResult:
    """Everything one audit found."""

    project_path: str
    timestamp: str
    total_score: int
    grade: str
    checks: list[CheckResult]
    summary: dict[str, int]
    categories: dict[str, int | None]  # None when nothing in the category was checked
    python_files_scanned: int
    lines_of_code: int


def check(
    check_id: str,
    category: str,
    severity: str,
    points: int,
    ok: bool,
    good: tuple[str, str],
    bad: tuple[str, str],
    suggestion: str,
) -> CheckResult:
    """Build the result of a check that either passes or costs all of its points."""
    title, message = good if ok else bad
    return CheckResult(
        check_id=check_id,
        category=category,
        severity=severity,
        passed=ok,
        title=title,
        message=message,
        suggestion="" if ok else suggestion,
        score_impact=0 if ok else -points,
        max_points=points,
    )
