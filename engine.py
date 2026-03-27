"""engine.py — Orchestrates all checkers and produces AuditResult."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from devaudit.models import CheckResult, AuditResult
from devaudit.scorer import calculate_score, calculate_grade, calculate_category_scores

# Re-export so callers can do `from devaudit.engine import CheckResult`
__all__ = ["CheckResult", "AuditResult", "run_audit"]


def _count_python_files(project_path: Path) -> tuple[int, int]:
    """Return (file_count, total_lines) for all .py files, skipping env dirs."""
    skip_dirs = {"venv", ".venv", "env", "node_modules", ".git", "__pycache__"}
    file_count = 0
    total_lines = 0
    for py_file in project_path.rglob("*.py"):
        if any(part in skip_dirs for part in py_file.parts):
            continue
        file_count += 1
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")
            total_lines += len(content.splitlines())
        except OSError:
            pass
    return file_count, total_lines


def run_audit(project_path: Path, skip: list[str] | None = None) -> AuditResult:
    """Run all checkers and return a complete AuditResult."""
    from devaudit.checkers import structure, secrets, imports, naming, tests, readme

    skip = skip or []
    all_checks: list[CheckResult] = []

    checker_map = {
        "structure": structure,
        "secrets": secrets,
        "imports": imports,
        "naming": naming,
        "tests": tests,
        "readme": readme,
    }

    for name, module in checker_map.items():
        if name in skip:
            continue
        try:
            results = module.run(project_path)
            all_checks.extend(results)
        except Exception as exc:
            all_checks.append(CheckResult(
                check_id=f"{name}-checker-error",
                category="Structure",
                severity="warning",
                passed=False,
                title=f"{name.capitalize()} checker encountered an error",
                message=f"Unexpected error: {exc}",
                suggestion="This may be a DevAudit bug. Please report it on GitHub.",
                score_impact=0,
            ))

    py_files, loc = _count_python_files(project_path)
    total_score = calculate_score(all_checks)
    grade = calculate_grade(total_score)
    categories = calculate_category_scores(all_checks)

    failed = [c for c in all_checks if not c.passed]
    passed_list = [c for c in all_checks if c.passed]
    warnings_list = [c for c in failed if c.severity == "warning"]

    return AuditResult(
        project_path=str(project_path.resolve()),
        timestamp=datetime.now(timezone.utc).isoformat(),
        total_score=total_score,
        grade=grade,
        checks=all_checks,
        summary={
            "passed": len(passed_list),
            "failed": len(failed),
            "warnings": len(warnings_list),
        },
        categories=categories,
        python_files_scanned=py_files,
        lines_of_code=loc,
    )
