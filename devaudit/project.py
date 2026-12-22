"""The files of the project being audited, read once and shared by every checker."""

from __future__ import annotations

import ast
import fnmatch
import os
import subprocess
from functools import cached_property
from pathlib import Path, PurePosixPath

SKIP_DIRS = {
    ".eggs", ".git", ".hg", ".mypy_cache", ".nox", ".pytest_cache", ".ruff_cache", ".svn", ".tox", ".venv",
    "__pycache__", "env", "node_modules", "site-packages", "venv",
}  # fmt: skip
MAX_BYTES = 1_000_000


class Project:
    """A project folder. File names are relative to it and use forward slashes."""

    def __init__(self, path: Path, exclude: list[str] | None = None) -> None:
        self.path = path.resolve()
        self.exclude = exclude or []
        self._text: dict[str, str | None] = {}
        self._trees: dict[str, ast.Module | SyntaxError] = {}

    @cached_property
    def tracked(self) -> set[str] | None:
        """The files git tracks, or None when the folder is not in a git repository."""
        return self._git("ls-files", "-z", "--cached")

    def _git(self, *command: str) -> set[str] | None:
        try:
            done = subprocess.run(
                ["git", "-C", str(self.path), *command], capture_output=True, timeout=30, check=False
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if done.returncode != 0:
            return None
        return {name for name in done.stdout.decode("utf-8", "replace").split("\0") if name}

    @cached_property
    def files(self) -> list[str]:
        """Every file that belongs to the project. Files that git ignores do not count."""
        names = self._git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
        # An empty answer means the folder itself is ignored by a repository above it.
        found = self._walk() if not names else [n for n in names if (self.path / n).is_file()]
        return sorted(n for n in found if not self._skipped(n))

    def _walk(self) -> list[str]:
        found = []
        for folder, dirs, names in os.walk(self.path):
            here = Path(folder)
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (here / d / "pyvenv.cfg").exists()]
            found += [(here / name).relative_to(self.path).as_posix() for name in names]
        return found

    def _skipped(self, name: str) -> bool:
        parts = PurePosixPath(name).parts
        if any(part in SKIP_DIRS for part in parts[:-1]):
            return True
        return any(
            fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(name, f"{pattern.rstrip('/')}/*")
            for pattern in self.exclude
        )

    @cached_property
    def python_files(self) -> list[str]:
        return [name for name in self.files if name.endswith(".py")]

    @cached_property
    def top_level(self) -> list[str]:
        """The names of the files in the project folder itself."""
        return [name for name in self.files if "/" not in name]

    def text(self, name: str) -> str | None:
        """The contents of a file, or None if it is binary, very large or cannot be read."""
        if name not in self._text:
            self._text[name] = self._read(name)
        return self._text[name]

    def _read(self, name: str) -> str | None:
        try:
            with open(self.path / name, "rb") as file:
                data = file.read(MAX_BYTES + 1)
        except OSError:
            return None
        if len(data) > MAX_BYTES or b"\0" in data:
            return None
        return data.decode("utf-8-sig", errors="replace")

    def tree(self, name: str) -> ast.Module | SyntaxError:
        """The parsed file, or the error that stopped Python from parsing it."""
        if name not in self._trees:
            try:
                self._trees[name] = ast.parse(self.text(name) or "", filename=name)
            except SyntaxError as error:
                self._trees[name] = error
            except (ValueError, RecursionError) as error:
                self._trees[name] = SyntaxError(str(error))
        return self._trees[name]

    def parsed(self) -> list[tuple[str, ast.Module]]:
        """Every Python file that parses, with its tree."""
        pairs = [(name, self.tree(name)) for name in self.python_files]
        return [(name, tree) for name, tree in pairs if isinstance(tree, ast.Module)]


def is_test_file(name: str) -> bool:
    """True for files that test runners collect, and for anything inside a tests folder."""
    path = PurePosixPath(name)
    return bool({"test", "tests"} & set(path.parts[:-1])) or is_test_module(name)


def is_test_module(name: str) -> bool:
    """True for test_*.py, *_test.py and Django's tests.py."""
    file = PurePosixPath(name).name
    return file == "tests.py" or fnmatch.fnmatch(file, "test_*.py") or fnmatch.fnmatch(file, "*_test.py")
