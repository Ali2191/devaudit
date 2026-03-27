"""naming.py — PEP 8 naming convention checks via AST."""
from __future__ import annotations
import ast
import re
from pathlib import Path
from devaudit.models import CheckResult

_SKIP_DIRS = {"venv", ".venv", "env", "__pycache__", ".git"}
_SNAKE_CASE = re.compile(r'^_?[a-z][a-z0-9_]*$')
_PASCAL_CASE = re.compile(r'^[A-Z][a-zA-Z0-9]*$')
_VALID_CONSTANT = re.compile(r'^_?[A-Z][A-Z0-9_]*$|^_?[a-z][a-z0-9_]*$')
_DUNDER = re.compile(r'^__[a-z]+__$')


def _iter_python_files(project_path: Path):
    for py_file in project_path.rglob("*.py"):
        if any(part in _SKIP_DIRS for part in py_file.parts):
            continue
        # Skip tests/fixtures directories relative to project root
        try:
            rel_parts = py_file.relative_to(project_path).parts
            if len(rel_parts) >= 2 and rel_parts[0] in {"tests", "test"} and rel_parts[1] == "fixtures":
                continue
        except ValueError:
            pass
        yield py_file


def run(project_path: Path) -> list[CheckResult]:
    """Check PEP 8 naming conventions across the project."""
    fn_violations: list[tuple[str, str]] = []   # (filename, func_name)
    cls_violations: list[tuple[str, str]] = []
    const_violations: list[tuple[str, str]] = []

    for py_file in _iter_python_files(project_path):
        try:
            source = py_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source, filename=str(py_file))
        except (SyntaxError, OSError):
            continue

        rel = str(py_file.relative_to(project_path))

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
                if _DUNDER.match(name):
                    continue
                if not _SNAKE_CASE.match(name):
                    fn_violations.append((rel, name))

            elif isinstance(node, ast.ClassDef):
                name = node.name
                if not _PASCAL_CASE.match(name):
                    cls_violations.append((rel, name))

        # Module-level constants only
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        name = target.id
                        if not _VALID_CONSTANT.match(name) and not _DUNDER.match(name):
                            const_violations.append((rel, name))

    results: list[CheckResult] = []

    def _fmt(violations: list[tuple[str, str]], limit: int = 3) -> str:
        examples = [f"`{n}` in {f}" for f, n in violations[:limit]]
        suffix = f" (+{len(violations) - limit} more)" if len(violations) > limit else ""
        return ", ".join(examples) + suffix

    if fn_violations:
        results.append(CheckResult(
            check_id="function-naming",
            category="Quality",
            severity="warning",
            passed=False,
            title=f"Non-snake_case function names ({len(fn_violations)} found)",
            message=f"Functions not following snake_case: {_fmt(fn_violations)}",
            suggestion="Rename functions to snake_case per PEP 8. E.g. getUserData → get_user_data",
            score_impact=-5,
        ))
    else:
        results.append(CheckResult(
            check_id="function-naming",
            category="Quality",
            severity="info",
            passed=True,
            title="Function naming conventions followed",
            message="All function names use snake_case.",
            suggestion="",
            score_impact=0,
        ))

    if cls_violations:
        results.append(CheckResult(
            check_id="class-naming",
            category="Quality",
            severity="warning",
            passed=False,
            title=f"Non-PascalCase class names ({len(cls_violations)} found)",
            message=f"Classes not following PascalCase: {_fmt(cls_violations)}",
            suggestion="Rename classes to PascalCase per PEP 8. E.g. user_manager → UserManager",
            score_impact=-5,
        ))
    else:
        results.append(CheckResult(
            check_id="class-naming",
            category="Quality",
            severity="info",
            passed=True,
            title="Class naming conventions followed",
            message="All class names use PascalCase.",
            suggestion="",
            score_impact=0,
        ))

    if const_violations:
        results.append(CheckResult(
            check_id="constant-naming",
            category="Quality",
            severity="warning",
            passed=False,
            title=f"Mixed module-level variable naming ({len(const_violations)} found)",
            message=f"Module-level variables with inconsistent naming: {_fmt(const_violations)}",
            suggestion="Use ALL_CAPS for constants and snake_case for variables at module level.",
            score_impact=-5,
        ))
    else:
        results.append(CheckResult(
            check_id="constant-naming",
            category="Quality",
            severity="info",
            passed=True,
            title="Module-level variable naming consistent",
            message="Module-level variables follow consistent naming conventions.",
            suggestion="",
            score_impact=0,
        ))

    return results
