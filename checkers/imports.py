"""imports.py — AST-based unused import detection."""
from __future__ import annotations
import ast
from pathlib import Path
from devaudit.models import CheckResult

_SKIP_ABS_DIRS = {"venv", ".venv", "env", "__pycache__", ".git"}


def _should_skip(py_file: Path, project_path: Path) -> bool:
    """Skip files in env dirs or in tests/ subdirs relative to project root."""
    # Always skip venv/cache dirs (any level)
    if any(part in _SKIP_ABS_DIRS for part in py_file.parts):
        return True
    # Skip __init__.py (re-exports valid)
    if py_file.name == "__init__.py":
        return True
    # Skip tests/ relative to the project root (not absolute path)
    try:
        rel_parts = py_file.relative_to(project_path).parts
        if rel_parts and rel_parts[0] in {"tests", "test"}:
            return True
    except ValueError:
        pass
    return False


def _get_imported_names(tree: ast.Module) -> dict[str, str]:
    """Return {local_name: original_name} for all imports in tree."""
    imported: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname if alias.asname else alias.name.split(".")[0]
                imported[local] = alias.name
        elif isinstance(node, ast.ImportFrom):
            # Skip __future__ imports — these are compile-time pragmas, not runtime names
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name == "*":
                    continue
                local = alias.asname if alias.asname else alias.name
                imported[local] = alias.name
    return imported


def _get_used_names(tree: ast.Module) -> set[str]:
    """Return all Name and Attribute root names used in the tree."""
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            root = node
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name):
                used.add(root.id)
    return used


def run(project_path: Path) -> list[CheckResult]:
    """Detect unused imports across all Python source files."""
    results: list[CheckResult] = []
    total_deduction = 0

    for py_file in project_path.rglob("*.py"):
        if _should_skip(py_file, project_path):
            continue

        try:
            source = py_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source, filename=str(py_file))
        except (SyntaxError, OSError):
            continue

        imported = _get_imported_names(tree)
        used = _get_used_names(tree)
        unused = {local: orig for local, orig in imported.items() if local not in used}

        if unused:
            deduction = -3 if total_deduction < 15 else 0
            total_deduction += 3
            unused_list = ", ".join(sorted(unused.keys()))
            rel_path = py_file.relative_to(project_path)
            results.append(CheckResult(
                check_id="unused-imports",
                category="Quality",
                severity="warning",
                passed=False,
                title=f"Unused imports in {py_file.name}",
                message=f"Unused imports in {rel_path}: {unused_list}",
                suggestion="Remove unused imports or run `autoflake --remove-all-unused-imports -i yourfile.py`",
                file_path=str(py_file),
                score_impact=deduction,
            ))

    if not results:
        results.append(CheckResult(
            check_id="no-unused-imports",
            category="Quality",
            severity="info",
            passed=True,
            title="No unused imports detected",
            message="All imports appear to be used across scanned files.",
            suggestion="",
            score_impact=0,
        ))

    return results
