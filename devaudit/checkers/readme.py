"""Does the README tell a stranger what they need to know?"""

from __future__ import annotations

import re

from devaudit.models import CheckResult, check
from devaudit.project import Project

INSTALL = re.compile(
    r"\b(pip|pipx|uv|poetry|conda|brew|docker|git clone|npm)\b|\binstall|\bset ?up\b|getting started", re.I
)
USAGE = re.compile(r"\busage\b|\bexamples?\b|how to use|\buse it\b|\bquick ?start\b|\brun(ning)?\b", re.I)
EXAMPLE = re.compile(r"^\s*(```|~~~) ?(python|py|pycon)\b|^\s*>>> ", re.M)
CODE = re.compile(r"^\s*(```|~~~)|^\s*\.\. code|::\s*$|^(    |\t)\S", re.M)


def run(project: Project) -> list[CheckResult]:
    name = next((n for n in project.top_level if re.fullmatch(r"readme(\.(md|rst|txt|markdown))?", n, re.I)), None)
    results = [
        check(
            "has-readme", "Docs", "critical", 10,
            name is not None,
            ("README", "Found."),
            ("Missing README", "There is no README in the project folder."),
            "Add a README.md that says what the project does, how to install it and how to use it.",
        )
    ]  # fmt: skip
    if name is None:
        return results
    text = project.text(name) or ""
    words = len(re.findall(r"\w+", re.sub(r"!?\[[^]]*]\([^)]*\)", " ", text)))
    return [
        *results,
        check(
            "readme-has-description", "Docs", "warning", 5,
            words > 50,
            ("The README explains the project", f"It has {words} words."),
            ("The README is very short", f"It has {words} words."),
            "Say what the project does, who it is for and why you made it.",
        ),
        check(
            "readme-has-installation", "Docs", "warning", 4,
            bool(INSTALL.search(text)),
            ("The README says how to install", "Found."),
            ("The README does not say how to install", "It has no install steps."),
            "Add an Install section with the exact commands.",
        ),
        check(
            "readme-has-usage", "Docs", "info", 3,
            bool(EXAMPLE.search(text) or (USAGE.search(text) and CODE.search(text))),
            ("The README shows how to use it", "Found an example."),
            ("The README has no example", "It never shows a command or a piece of code to try."),
            "Add a Usage section with an example that can be copied.",
        ),
    ]  # fmt: skip
