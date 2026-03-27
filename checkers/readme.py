"""readme.py — README quality checks."""
from __future__ import annotations
import re
from pathlib import Path
from devaudit.models import CheckResult


def _find_readme(project_path: Path) -> Path | None:
    """Return the README file path if it exists."""
    for f in project_path.iterdir():
        if f.is_file() and f.name.lower() in {"readme.md", "readme.rst", "readme.txt"}:
            return f
    return None


def run(project_path: Path) -> list[CheckResult]:
    """Analyze README quality if it exists."""
    readme_path = _find_readme(project_path)
    if not readme_path:
        return []  # structure.py handles the missing README check

    try:
        content = readme_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    results: list[CheckResult] = []
    words = content.split()

    # CHECK: readme-has-description
    has_desc = len(words) > 50
    results.append(CheckResult(
        check_id="readme-has-description",
        category="Docs",
        severity="warning",
        passed=has_desc,
        title="README has meaningful description" if has_desc else "README is too brief",
        message=f"README contains {len(words)} words." + ("" if has_desc else " Aim for 50+ words."),
        suggestion="Add a description of what your project does, who it's for, and why it exists.",
        score_impact=0 if has_desc else -5,
    ))

    # CHECK: readme-has-installation
    has_install = bool(re.search(r'(install|pip install|getting.started)', content, re.IGNORECASE))
    results.append(CheckResult(
        check_id="readme-has-installation",
        category="Docs",
        severity="warning",
        passed=has_install,
        title="README has installation instructions" if has_install else "README missing installation section",
        message="Installation instructions found." if has_install else "No installation instructions detected.",
        suggestion="Add an Installation section with `pip install your-package` or setup steps.",
        score_impact=0 if has_install else -4,
    ))

    # CHECK: readme-has-usage
    has_usage = bool(re.search(r'(usage|example|how.to.use|quickstart)', content, re.IGNORECASE))
    results.append(CheckResult(
        check_id="readme-has-usage",
        category="Docs",
        severity="info",
        passed=has_usage,
        title="README has usage examples" if has_usage else "README missing usage section",
        message="Usage section or examples found." if has_usage else "No usage examples detected.",
        suggestion="Add a Usage section with code examples showing how to use your project.",
        score_impact=0 if has_usage else -3,
    ))

    # CHECK: readme-has-badges (bonus: +3)
    has_badges = bool(re.search(r'!\[.*?\]\(https?://(img\.shields\.io|badges\.frapsoft)', content))
    results.append(CheckResult(
        check_id="readme-has-badges",
        category="Docs",
        severity="info",
        passed=has_badges,
        title="README has status badges" if has_badges else "No badges in README",
        message="shields.io badges found." if has_badges else "No status badges detected.",
        suggestion="Add shields.io badges for PyPI version, Python version, and license. They look professional.",
        score_impact=3 if has_badges else 0,
    ))

    return results
