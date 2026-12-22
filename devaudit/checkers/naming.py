"""Do names follow PEP 8?"""

from __future__ import annotations

import ast
import re

from devaudit.models import CheckResult, check
from devaudit.project import Project, is_test_file

FUNCTION = re.compile(r"_*[^\W\dA-Z][^\WA-Z]*|_+|__\w+__")
# Names that Python itself asks for: ast.NodeVisitor, http.server, cmd and unittest.
REQUIRED = re.compile(r"(visit|leave|depart|do|test|help|complete)_\w+")
CLASS = re.compile(r"_*[A-Z][^\W_]*_?")
VARIABLE = re.compile(r"_*[^\WA-Z]+|_*[^\Wa-z]+|_*[A-Z][^\W_]*(_co|_contra)?|_*T_\w+|__\w+__")

Found = list[tuple[str, int, str]]
ALLOWED = 0.02  # a big project may have a few names that come from somewhere else


def run(project: Project) -> list[CheckResult]:
    functions: Found = []
    classes: Found = []
    variables: Found = []
    totals = {"functions": 0, "classes": 0, "variables": 0}
    for file, tree in project.parsed():
        if is_test_file(file):
            continue
        for node in ast.walk(tree):
            totals["functions"] += isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            if isinstance(node, ast.ClassDef):
                totals["classes"] += 1
                if not CLASS.fullmatch(node.name):
                    classes.append((file, node.lineno, node.name))
                # A class that extends another may have to use the names its parent chose, like setUp.
                functions += [(file, *f) for f in _functions(node.body) if not (node.bases or node.keywords)]
            elif isinstance(getattr(node, "body", None), list):
                functions += [(file, *f) for f in _functions(node.body)]
        names = _variables(tree)
        totals["variables"] += len(names)
        variables += [(file, line, name) for line, name in names if not VARIABLE.fullmatch(name)]
    return [
        _result(
            "function-naming", "Function names", functions, totals["functions"], "snake_case",
            "getUserData becomes get_user_data",
        ),
        _result(
            "class-naming", "Class names", classes, totals["classes"], "PascalCase",
            "user_manager becomes UserManager",
        ),
        _result(
            "constant-naming", "Module variables", variables, totals["variables"], "snake_case or ALL_CAPS",
            "maxRetries becomes MAX_RETRIES if it never changes, max_retries if it does",
        ),
    ]  # fmt: skip


def _functions(body: list[ast.stmt]) -> list[tuple[int, str]]:
    return [
        (node.lineno, node.name)
        for node in body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and not FUNCTION.fullmatch(node.name)
        and not REQUIRED.fullmatch(node.name)
    ]


def _variables(tree: ast.Module) -> list[tuple[int, str]]:
    found = []
    for node in tree.body:
        targets: list[ast.expr] = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        for target in targets:
            for name in ast.walk(target):
                if isinstance(name, ast.Name) and isinstance(name.ctx, ast.Store):
                    found.append((node.lineno, name.id))
    return found


def _result(check_id: str, what: str, found: Found, total: int, style: str, example: str) -> CheckResult:
    found.sort()
    shown = ", ".join(f"{name} ({file}:{line})" for file, line, name in found[:3])
    more = f" and {len(found) - 3} more" if len(found) > 3 else ""
    return check(
        check_id, "Quality", "warning", 5,
        len(found) <= total * ALLOWED,
        (f"{what} follow PEP 8", f"{total - len(found)} of {total} use {style}."),
        (f"{what} that break PEP 8: {len(found)}", f"Not {style}: {shown}{more}"),
        f"Rename them. For example, {example}.",
    )  # fmt: skip
