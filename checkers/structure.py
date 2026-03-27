"""structure.py — File/folder existence checks."""
from __future__ import annotations
from pathlib import Path
from devaudit.models import CheckResult


def run(project_path: Path) -> list[CheckResult]:
    """Run all structure checks on the project path."""
    return [
        _check_requirements(project_path),
        _check_readme(project_path),
        _check_gitignore(project_path),
        _check_license(project_path),
        _check_env_example(project_path),
        _check_no_venv_committed(project_path),
    ]


def _check_requirements(p: Path) -> CheckResult:
    """Check for requirements.txt, pyproject.toml, setup.py, or setup.cfg."""
    candidates = ["requirements.txt", "pyproject.toml", "setup.py", "setup.cfg"]
    found = any((p / f).exists() for f in candidates)
    return CheckResult(
        check_id="has-requirements",
        category="Structure",
        severity="critical",
        passed=found,
        title="Dependency file" if found else "Missing dependency file",
        message="Found a dependency specification file." if found
                else "No requirements.txt, pyproject.toml, setup.py, or setup.cfg found.",
        suggestion="Run `pip freeze > requirements.txt` or use `poetry init`.",
        score_impact=0 if found else -15,
    )


def _check_readme(p: Path) -> CheckResult:
    """Check for a README file (any common format, case-insensitive)."""
    files = [f.name.lower() for f in p.iterdir() if f.is_file()]
    found = any(f in {"readme.md", "readme.rst", "readme.txt"} for f in files)
    return CheckResult(
        check_id="has-readme",
        category="Structure",
        severity="critical",
        passed=found,
        title="README file" if found else "Missing README",
        message="README file found." if found
                else "No README.md, README.rst, or README.txt found.",
        suggestion="Add a README.md describing what your project does, how to install it, and how to use it.",
        score_impact=0 if found else -10,
    )


def _check_gitignore(p: Path) -> CheckResult:
    """Check for a .gitignore file in the project root."""
    found = (p / ".gitignore").exists()
    return CheckResult(
        check_id="has-gitignore",
        category="Structure",
        severity="warning",
        passed=found,
        title=".gitignore present" if found else "Missing .gitignore",
        message=".gitignore found." if found else "No .gitignore file in project root.",
        suggestion="Add a .gitignore. Use gitignore.io for Python templates.",
        score_impact=0 if found else -8,
    )


def _check_license(p: Path) -> CheckResult:
    """Check for a LICENSE file."""
    files = [f.name.lower() for f in p.iterdir() if f.is_file()]
    found = any(f in {"license", "license.md", "license.txt"} for f in files)
    return CheckResult(
        check_id="has-license",
        category="Structure",
        severity="info",
        passed=found,
        title="LICENSE file" if found else "Missing LICENSE",
        message="LICENSE file found." if found else "No LICENSE file found.",
        suggestion="Add a LICENSE file. MIT is a good default for open source.",
        score_impact=0 if found else -5,
    )


def _check_env_example(p: Path) -> CheckResult:
    """Fail if .env exists but .env.example does not."""
    has_env = (p / ".env").exists()
    has_example = (p / ".env.example").exists()
    if not has_env:
        return CheckResult(
            check_id="has-env-example",
            category="Structure",
            severity="warning",
            passed=True,
            title="No .env file (skipped)",
            message="No .env file found; .env.example check skipped.",
            suggestion="",
            score_impact=0,
        )
    passed = has_example
    return CheckResult(
        check_id="has-env-example",
        category="Structure",
        severity="warning",
        passed=passed,
        title=".env.example present" if passed else "Missing .env.example",
        message=".env.example found alongside .env." if passed
                else ".env exists but .env.example is missing.",
        suggestion="Add a .env.example with placeholder values so collaborators know what environment variables are needed.",
        score_impact=0 if passed else -7,
    )


def _check_no_venv_committed(p: Path) -> CheckResult:
    """Check if venv/, .venv/, env/, or __pycache__/ exist at the root and are NOT gitignored."""
    gitignore_content = ""
    gitignore_path = p / ".gitignore"
    if gitignore_path.exists():
        try:
            gitignore_content = gitignore_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            pass

    offenders = []
    for d in ["venv", ".venv", "env", "__pycache__"]:
        if (p / d).is_dir():
            # Only flag if NOT mentioned in .gitignore
            if d not in gitignore_content and f"{d}/" not in gitignore_content:
                offenders.append(d)
    passed = len(offenders) == 0
    return CheckResult(
        check_id="no-venv-committed",
        category="Structure",
        severity="critical",
        passed=passed,
        title="No virtual env committed" if passed else "Virtual environment committed",
        message="No virtual environment or cache directories found in root." if passed
                else f"Found committed directories that should be ignored: {', '.join(offenders)}",
        suggestion="Add venv/ and __pycache__/ to .gitignore immediately. Virtual environments should never be committed.",
        score_impact=0 if passed else -12,
    )
