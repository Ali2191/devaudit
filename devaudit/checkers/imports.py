"""Does every file parse, and is everything that it imports used?"""

from __future__ import annotations

import ast
import re
from pathlib import PurePosixPath

from devaudit.models import CheckResult
from devaudit.project import Project, is_test_file

POINTS = 3
MOST = 15
BROKEN_POINTS = 10
NOQA = re.compile(r"#\s*(noqa(?!:)|noqa:[^#]*\bF401\b|type:\s*ignore\[unused|pylint:.*unused-import)", re.IGNORECASE)
WHOLE_FILE = re.compile(r"^\s*#\s*(flake8|ruff):\s*noqa(?!:)|^\s*#\s*(flake8|ruff):\s*noqa:.*\bF401\b", re.I | re.M)
NAME = re.compile(r"[^\W\d]\w*")


def run(project: Project) -> list[CheckResult]:
    return [*_broken_files(project), *_unused(project)]


def _broken_files(project: Project) -> list[CheckResult]:
    # Broken files in a tests folder are usually there on purpose, as something to test with.
    broken = [(name, project.tree(name)) for name in project.python_files if not is_test_file(name)]
    errors = [(name, error) for name, error in broken if isinstance(error, SyntaxError)]
    if not errors:
        return [
            CheckResult(
                "python-parses", "Quality", "critical", True,
                "Every Python file parses", "No syntax errors.", max_points=BROKEN_POINTS,
            )
        ]  # fmt: skip
    return [
        CheckResult(
            check_id="python-parses",
            category="Quality",
            severity="critical",
            passed=False,
            title=f"Syntax error in {PurePosixPath(name).name}",
            message=f"Python cannot read this file: {error.msg}.",
            suggestion=f"Fix the line, then check it with `python -m py_compile {name}`.",
            file_path=name,
            line_number=error.lineno,
            score_impact=-BROKEN_POINTS if number == 0 else 0,
            max_points=BROKEN_POINTS if number == 0 else 0,
        )
        for number, (name, error) in enumerate(errors)
    ]


def _unused(project: Project) -> list[CheckResult]:
    results: list[CheckResult] = []
    passed_on = _imported_from(project)
    for name, tree in project.parsed():
        # An __init__.py imports things so that other files can find them there.
        if PurePosixPath(name).name == "__init__.py" or is_test_file(name):
            continue
        unused = unused_imports(tree, project.text(name) or "")
        for taken in passed_on.get(PurePosixPath(name).stem, ()):
            unused.pop(taken, None)
        if not unused:
            continue
        cost = POINTS if len(results) * POINTS < MOST else 0
        results.append(
            CheckResult(
                check_id="unused-imports",
                category="Quality",
                severity="warning",
                passed=False,
                title=f"Unused imports in {PurePosixPath(name).name}",
                message="Never used: " + ", ".join(sorted(unused)),
                suggestion=f"Remove them by hand, or with `ruff check --select F401 --fix {name}`.",
                file_path=name,
                line_number=min(unused.values()),
                score_impact=-cost,
                max_points=cost,
            )
        )
    if results:
        results[0].max_points += MOST - sum(result.max_points for result in results)
        return results
    return [
        CheckResult(
            "unused-imports", "Quality", "warning", True,
            "No unused imports", "Everything that is imported is used.", max_points=MOST,
        )
    ]  # fmt: skip


def _imported_from(project: Project) -> dict[str, set[str]]:
    """What the project's files import from each module, by the last part of the module's name."""
    names: dict[str, set[str]] = {}
    for _, tree in project.parsed():
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                names.setdefault(node.module.split(".")[-1], set()).update(alias.name for alias in node.names)
    return names


def unused_imports(tree: ast.Module, source: str) -> dict[str, int]:
    """The imported names that the file never uses, with the line of each."""
    if WHOLE_FILE.search(source):
        return {}
    lines = source.splitlines()
    imported: dict[str, int] = {}
    for node in _imports(tree):
        if any(NOQA.search(line) for line in lines[node.lineno - 1 : node.end_lineno]):
            continue
        for alias in node.names:
            # `import name as name` is the way to say that a name is meant for other files.
            if alias.name != "*" and alias.asname != alias.name:
                imported[alias.asname or alias.name.split(".")[0]] = node.lineno
    used = _used(tree)
    return {name: line for name, line in imported.items() if name not in used}


def _imports(node: ast.AST) -> list[ast.Import | ast.ImportFrom]:
    """Every import, without `from __future__` and those that only test whether a package is there."""
    found: list[ast.Import | ast.ImportFrom] = []
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.Import) or (isinstance(child, ast.ImportFrom) and child.module != "__future__"):
            found.append(child)
        elif isinstance(child, ast.Try) and any(_catches_import_error(handler) for handler in child.handlers):
            continue
        else:
            found += _imports(child)
    return found


def _catches_import_error(handler: ast.ExceptHandler) -> bool:
    if handler.type is None:
        return True
    names = {node.id for node in ast.walk(handler.type) if isinstance(node, ast.Name)}
    return bool(names & {"ImportError", "ModuleNotFoundError", "Exception"})


def _used(tree: ast.Module) -> set[str]:
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
            used.add(node.id)
        elif isinstance(node, ast.arg):
            used.add(node.arg)  # pytest fixtures are used by naming them as an argument
            used |= _in_strings(node.annotation)
        elif isinstance(node, ast.AnnAssign):
            used |= _in_strings(node.annotation)
            if "TypeAlias" in ast.dump(node.annotation):
                used |= _in_strings(node.value)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            used |= _in_strings(node.returns)
        elif isinstance(node, ast.Call) and node.args and _called(node) in {"cast", "TypeVar", "ForwardRef"}:
            for argument in [*node.args, *(keyword.value for keyword in node.keywords)]:
                used |= _in_strings(argument)
        elif isinstance(node, (ast.Assign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(target, ast.Name) and target.id == "__all__" for target in targets):
                used |= _in_strings(node.value)
    return used


def _called(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")


def _in_strings(node: ast.AST | None) -> set[str]:
    """The names inside quoted type hints, such as "list[Path]"."""
    if node is None:
        return set()
    texts = [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    return {name for text in texts for name in NAME.findall(text)}
