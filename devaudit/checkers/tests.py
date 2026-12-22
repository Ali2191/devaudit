"""Is the project tested?"""

from __future__ import annotations

import ast

from devaudit.models import CheckResult, check
from devaudit.project import Project, is_test_module


def run(project: Project) -> list[CheckResult]:
    trees = {name: tree for name, tree in project.parsed() if is_test_module(name)}
    counts = {name: _count(tree) for name, tree in trees.items()}
    # A file called tests.py is Django's way to keep tests, but it can also be code about tests, like this one.
    modules = [name for name in trees if counts[name] or not name.endswith("tests.py")]
    results = [
        check(
            "has-tests", "Testing", "warning", 18,
            bool(modules),
            ("Test files", f"Found {len(modules)}."),
            ("No tests", "There is no file called test_*.py or *_test.py."),
            "Create a tests folder with a test_something.py in it, and run it with pytest.",
        )
    ]  # fmt: skip
    if not modules:
        return results

    count = sum(counts.values())
    results.append(
        check(
            "has-test-functions", "Testing", "warning", 8,
            count > 0,
            ("Test functions", f"Found {count}."),
            ("The test files are empty", "They have no function whose name starts with test."),
            "Write functions such as `def test_adds_two_numbers():` with an assert inside.",
        )
    )  # fmt: skip
    code = [
        name
        for name, tree in project.parsed()
        if name not in modules and not _in_tests_folder(name) and _defines_something(tree)
    ]
    enough = len(modules) >= len(code) * 0.3 or count >= len(code) * 2
    results.append(
        check(
            "test-to-code-ratio", "Testing", "info", 5,
            enough,
            ("Enough tests for the size", f"{count} tests in {len(modules)} files, for {len(code)} files of code."),
            ("Few tests for the size", f"{count} tests in {len(modules)} files, for {len(code)} files of code."),
            "Start with the files that would hurt most if they broke.",
        )
    )  # fmt: skip
    return results


def _in_tests_folder(name: str) -> bool:
    return bool({"test", "tests"} & set(name.split("/")[:-1]))


def _count(tree: ast.Module) -> int:
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    return sum(isinstance(node, functions) and node.name.startswith("test") for node in ast.walk(tree))


def _defines_something(tree: ast.Module) -> bool:
    """Empty __init__.py files and settings do not need a test."""
    return any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) for node in tree.body)
