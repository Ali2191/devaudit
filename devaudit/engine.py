"""Runs the checkers and puts their results together."""

from __future__ import annotations

from collections.abc import Collection
from datetime import datetime, timezone
from pathlib import Path

from devaudit import scorer
from devaudit.checkers import CHECKERS
from devaudit.models import AuditResult, CheckResult
from devaudit.project import Project


class NoPythonError(Exception):
    """The folder has no Python files, so there is nothing to score."""


def run_audit(path: Path | str, skip: Collection[str] = (), exclude: Collection[str] = ()) -> AuditResult:
    """Audit the project in `path`. `skip` names checkers, `exclude` holds file patterns to leave out."""
    project = Project(Path(path), list(exclude))
    if not project.python_files:
        raise NoPythonError(f"There are no Python files in {project.path}")

    checks: list[CheckResult] = []
    for name, run in CHECKERS.items():
        if name not in skip:
            checks += run(project)

    failed = [check for check in checks if not check.passed]
    score = scorer.total_score(checks)
    return AuditResult(
        project_path=str(project.path),
        timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        total_score=score,
        grade=scorer.grade_for(score),
        checks=checks,
        summary={
            "passed": len(checks) - len(failed),
            "failed": len(failed),
            "critical": sum(check.severity == "critical" for check in failed),
            "warnings": sum(check.severity == "warning" for check in failed),
        },
        categories=scorer.category_scores(checks),
        python_files_scanned=len(project.python_files),
        lines_of_code=sum(len((project.text(name) or "").splitlines()) for name in project.python_files),
    )
