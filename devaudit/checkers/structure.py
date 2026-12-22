"""Are the files that every shared project needs there?"""

from __future__ import annotations

import re

from devaudit.models import CheckResult, check
from devaudit.project import Project

DEPENDENCY_FILES = {"environment.yml", "environment.yaml", "pipfile", "pyproject.toml", "setup.cfg", "setup.py"}
LICENCE = re.compile(r"(un)?licen[sc]e([.-].*)?|copying(\..*)?", re.IGNORECASE)
ENV_EXAMPLE = re.compile(r"\.?env[._-](example|sample|template|dist)|(example|sample|template)\.env", re.IGNORECASE)
JUNK = {"__pycache__", "env", "venv", ".venv", "site-packages"}


def run(project: Project) -> list[CheckResult]:
    names = {name.lower() for name in project.top_level}
    results = [
        check(
            "has-requirements", "Structure", "critical", 15,
            bool(names & DEPENDENCY_FILES) or any(re.fullmatch(r"requirements.*\.(txt|in)", n) for n in names),
            ("Dependency file", "The project says which packages it needs."),
            ("Missing dependency file", "There is no pyproject.toml, requirements.txt, setup.py, Pipfile or similar."),
            "Add a pyproject.toml, or list the packages you use in requirements.txt.",
        ),
        check(
            "has-gitignore", "Structure", "warning", 8,
            ".gitignore" in names,
            (".gitignore", "Found."),
            ("Missing .gitignore", "There is no .gitignore in the project folder."),
            "Add one. GitHub's Python template is a good start: github.com/github/gitignore",
        ),
        check(
            "has-license", "Structure", "info", 5,
            any(LICENCE.fullmatch(name) for name in names),
            ("Licence", "Found."),
            ("Missing licence", "Without a licence, nobody else is allowed to use the code."),
            "Add a LICENSE file. choosealicense.com helps you pick one.",
        ),
    ]  # fmt: skip
    return [*results, _env_example(project), _nothing_generated(project)]


def _env_example(project: Project) -> CheckResult:
    folders = [project.path, *(project.path / name for name in {n.split("/")[0] for n in project.files if "/" in n})]
    missing = [
        folder.relative_to(project.path).as_posix()
        for folder in folders
        if (folder / ".env").is_file() and not any(ENV_EXAMPLE.fullmatch(f.name) for f in folder.iterdir())
    ]
    where = ", ".join("the project folder" if folder == "." else f"{folder}/" for folder in sorted(missing))
    return check(
        "has-env-example", "Structure", "warning", 7,
        not missing,
        ("Environment variables", "Nobody has to guess which environment variables are needed."),
        ("Missing .env.example", f"There is a .env file but no .env.example in {where}."),
        "Add a .env.example with the same names and made-up values.",
    )  # fmt: skip


def _nothing_generated(project: Project) -> CheckResult:
    """In a git repository, look at what is tracked. Elsewhere, look for folders that .gitignore does not cover."""
    if project.tracked is not None:
        found = {part for name in project.tracked for part in name.split("/")[:-1] if part in JUNK}
        # A folder called env can be ordinary code. It is an environment if it holds installed packages.
        if "env" in found and not any(re.match(r"(.*/)?env/(pyvenv\.cfg|lib/|Lib/)", n) for n in project.tracked):
            found.discard("env")
        problem = "Tracked by git: "
    else:
        ignored = {line.strip().strip("/") for line in (project.text(".gitignore") or "").splitlines()}
        found = {
            folder.name
            for folder in project.path.iterdir()
            if folder.is_dir() and folder.name not in ignored and (folder / "pyvenv.cfg").exists()
        }
        problem = "Not covered by .gitignore: "
    return check(
        "no-venv-committed", "Structure", "critical", 12,
        not found,
        ("No generated files", "No virtual environment or cache folder is part of the project."),
        ("Virtual environment or cache in the project", problem + ", ".join(sorted(found))),
        "Add the folder to .gitignore, then run `git rm -r --cached <folder>`.",
    )  # fmt: skip
