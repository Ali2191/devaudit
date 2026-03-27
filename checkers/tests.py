"""tests.py — Test structure and coverage checks."""
from __future__ import annotations
from pathlib import Path
from devaudit.models import CheckResult

_SKIP_DIRS = {"venv", ".venv", "env", "__pycache__", ".git"}


def _find_tests_dir(project_path: Path) -> Path | None:
    """Return tests/ or test/ dir if it exists, else None."""
    for name in ("tests", "test"):
        d = project_path / name
        if d.is_dir():
            return d
    return None


def _count_source_files(project_path: Path, tests_dir: Path | None) -> int:
    """Count .py files in project, excluding tests/ and env dirs."""
    count = 0
    for py_file in project_path.rglob("*.py"):
        if any(part in _SKIP_DIRS for part in py_file.parts):
            continue
        if tests_dir and str(py_file).startswith(str(tests_dir)):
            continue
        count += 1
    return count


def run(project_path: Path) -> list[CheckResult]:
    """Run test structure checks."""
    results: list[CheckResult] = []
    tests_dir = _find_tests_dir(project_path)

    # CHECK: has-tests-folder
    if tests_dir:
        results.append(CheckResult(
            check_id="has-tests-folder",
            category="Testing",
            severity="warning",
            passed=True,
            title="Tests directory found",
            message=f"Found tests directory at {tests_dir.name}/",
            suggestion="",
            score_impact=0,
        ))
    else:
        results.append(CheckResult(
            check_id="has-tests-folder",
            category="Testing",
            severity="warning",
            passed=False,
            title="No tests directory found",
            message="Neither tests/ nor test/ directory exists in the project root.",
            suggestion="Create a tests/ directory and add at least one test file.",
            score_impact=-10,
        ))
        return results

    # CHECK: has-test-files
    test_files = list(tests_dir.glob("test_*.py")) + list(tests_dir.glob("*_test.py"))
    if test_files:
        results.append(CheckResult(
            check_id="has-test-files",
            category="Testing",
            severity="warning",
            passed=True,
            title=f"{len(test_files)} test file(s) found",
            message=f"Found {len(test_files)} test file(s) in {tests_dir.name}/",
            suggestion="",
            score_impact=0,
        ))
    else:
        results.append(CheckResult(
            check_id="has-test-files",
            category="Testing",
            severity="warning",
            passed=False,
            title="Tests directory is empty",
            message=f"{tests_dir.name}/ exists but contains no test_*.py files.",
            suggestion="Add test_*.py files to your tests/ folder.",
            score_impact=-8,
        ))
        return results

    # CHECK: test-to-code-ratio
    source_count = _count_source_files(project_path, tests_dir)
    test_count = len(test_files)
    ratio_ok = test_count >= source_count * 0.3
    results.append(CheckResult(
        check_id="test-to-code-ratio",
        category="Testing",
        severity="info",
        passed=ratio_ok,
        title="Test coverage structure adequate" if ratio_ok else "Low test-to-code ratio",
        message=f"{test_count} test file(s) for {source_count} source file(s).",
        suggestion="Aim for at least one test file per source module." if not ratio_ok else "",
        score_impact=0 if ratio_ok else -5,
    ))

    # CHECK: uses-pytest-or-unittest
    uses_framework = False
    for tf in test_files:
        try:
            content = tf.read_text(encoding="utf-8", errors="ignore")
            if "import pytest" in content or "import unittest" in content:
                uses_framework = True
                break
        except OSError:
            continue

    results.append(CheckResult(
        check_id="uses-pytest-or-unittest",
        category="Testing",
        severity="info",
        passed=uses_framework,
        title="Test framework detected" if uses_framework else "No test framework detected",
        message="pytest or unittest found in test files." if uses_framework
                else "Test files don't import pytest or unittest.",
        suggestion="Use pytest for testing. Install with `pip install pytest`." if not uses_framework else "",
        score_impact=0 if uses_framework else -3,
    ))

    return results
