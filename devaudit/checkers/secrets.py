"""Are there passwords or keys in the files?"""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import PurePosixPath

from devaudit.models import CheckResult
from devaudit.project import Project, is_test_file

# Keys that can be recognised by their shape. They count everywhere, also in tests.
KEYS = {
    "AWS access key": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    "Anthropic key": r"\bsk-ant-[A-Za-z0-9_-]{32,}",
    "GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})",
    "GitLab token": r"\bglpat-[A-Za-z0-9_-]{20,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}",
    "OpenAI key": r"\bsk-(?!ant-)(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}",
    "PyPI token": r"\bpypi-[A-Za-z0-9_-]{50,}",
    "SendGrid key": r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}",
    "Slack token": r"\bxox[abeoprs]-[A-Za-z0-9-]{20,}",
    "Stripe key": r"\b[sr]k_live_[A-Za-z0-9]{20,}",
    "private key": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----\s*(?:\\n)?\s*(?:[A-Za-z0-9+/=]{30,}|$)",
}
KEY_PATTERNS = {kind: re.compile(pattern) for kind, pattern in KEYS.items()}

DATABASE = re.compile(
    r"\b(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|mariadb|redis|amqp)(?:\+\w+)?://"
    r"[^\s:/@'\"]*:([^\s@'\"]+)@([^\s/:'\"]+)"
)

# name = "value", "name": "value" and name: value, where the name says that the value is secret.
NAMED = re.compile(
    r"""(?ix) (?<![a-z0-9]) (?:[a-z0-9]+[_-])*
        (?P<name> password | passwd | pwd | secret | token | api_?-?key | apikey | secret_?-?key | access_?-?key
          | private_?-?key | auth_?-?token | client_?-?secret )
        ["']? \s* (?: :\s*str\s*= | = | : ) \s*
        (?P<prefix>[rbuf]{0,2}) (?P<quote>["']) (?P<value>[^"'\n]{6,}) (?P=quote)"""
)
PLACEHOLDER = re.compile(
    r"(?i)example|placeholder|change.?me|dummy|sample|your[_ -]|my[_-]?(secret|password|key)|insert|replace|todo|"
    r"redacted|\.\.\.|x{4,}|\*{3,}|<.*>|\$\{|\{\{|\{\w*\}|^%\(|^(password|secret|token|test|none|null|true|false)\w{0,4}$"
)
REGEX = re.compile(r"\\[bdsw]|\[[^]]*-[^]]*]|\(\?")
LOCAL = re.compile(
    r"(?i)localhost|127\.0\.0\.1|::1|0\.0\.0\.0|host\.docker\.internal|db|database|postgres|mysql|redis|mongo"
)

TEXT_FILES = {
    ".bash", ".cfg", ".conf", ".env", ".go", ".html", ".ini", ".ipynb", ".java", ".js", ".json", ".jsx", ".key", ".md",
    ".pem", ".php", ".properties", ".ps1", ".py", ".rb", ".rst", ".sh", ".sql", ".tf", ".tfvars", ".toml", ".ts",
    ".tsx", ".txt", ".vue", ".xml", ".yaml", ".yml", ".zsh",
}  # fmt: skip
SKIP_FILES = re.compile(
    r"(?i)(^|/)(package-lock\.json|[^/]*\.lock|[^/]*\.min\.js|[^/]*(example|sample|template)[^/]*)$"
)
POINTS = 20
MOST = 40


def run(project: Project) -> list[CheckResult]:
    findings = [finding for name in project.files if _scanned(name) for finding in _scan(project, name)]
    results: list[CheckResult] = []
    kinds: set[str] = set()
    for kind, name, line in findings:
        cost = 0 if kind in kinds or len(kinds) * POINTS >= MOST else POINTS
        kinds.add(kind)
        results.append(
            CheckResult(
                check_id="hardcoded-" + kind.lower().replace(" ", "-"),
                category="Security",
                severity="critical",
                passed=False,
                title=f"{kind[0].upper()}{kind[1:]} in the code",
                message=f"Line {line} looks like it holds a real {kind}.",
                suggestion="Read it from an environment variable, and replace the old one: git history still has it.",
                file_path=name,
                line_number=line,
                score_impact=-cost,
                max_points=cost,
            )
        )
    if results:
        results[0].max_points += MOST - sum(result.max_points for result in results)
        return results
    return [
        CheckResult(
            check_id="no-hardcoded-secrets",
            category="Security",
            severity="critical",
            passed=True,
            title="No passwords or keys in the files",
            message="Nothing that looks like a real password, key or token was found.",
            max_points=MOST,
        )
    ]


def _scanned(name: str) -> bool:
    path = PurePosixPath(name)
    known = path.suffix.lower() in TEXT_FILES or path.name.lower().startswith(".env") or path.name == "Dockerfile"
    return known and not SKIP_FILES.search(name)


def _scan(project: Project, name: str) -> list[tuple[str, str, int]]:
    found = []
    is_env = PurePosixPath(name).name.lower().startswith(".env")
    prose = name.lower().endswith((".md", ".rst", ".txt"))
    for number, line in enumerate((project.text(name) or "").splitlines(), start=1):
        if len(line) > 5000 or "devaudit: ignore" in line:
            continue
        kind = _key(line)
        if kind == "private key" and is_test_file(name):
            continue  # tests that need a certificate carry one with them
        if kind is None and not is_test_file(name) and not prose:
            kind = _named(line, is_env)
        if kind:
            found.append((kind, name, number))
    return found


def _key(line: str) -> str | None:
    for kind, pattern in KEY_PATTERNS.items():
        match = pattern.search(line)
        if match and not PLACEHOLDER.search(match[0]) and (kind == "private key" or _random(match[0])):
            return kind
    return None


def _named(line: str, is_env: bool) -> str | None:
    match = DATABASE.search(line)
    if match and not LOCAL.fullmatch(match[2]) and not PLACEHOLDER.search(match[1]) and match[1][0] not in "{$%<":
        return "database password"
    if is_env:  # values in .env files are usually written without quotes
        line = re.sub(r"^(\s*(?:export\s+)?\w+)\s*=\s*([^\s\"'#]+)\s*$", r'\1="\2"', line)
    for match in NAMED.finditer(line):
        value = match["value"]
        if PLACEHOLDER.search(value) or REGEX.search(value) or " " in value.strip() or "f" in match["prefix"].lower():
            continue
        is_password = match["name"].lower() in {"password", "passwd", "pwd"}
        if is_password and _password(value):
            return "password"
        if not is_password and len(value) >= 12 and _random(value):
            return "secret"
    return None


def _password(value: str) -> bool:
    """A password somebody chose. Plain words such as "current_password" are usually field names or labels."""
    return not re.fullmatch(r"[A-Za-z_.\-/]+", value) or (_random(value) and len(value) >= 12)


def _random(value: str) -> bool:
    """Real keys are close to random, with digits and letters mixed. Words, paths and repeats are not."""
    counts = Counter(value)
    entropy = -sum(n / len(value) * math.log2(n / len(value)) for n in counts.values())
    mixed = bool(re.search(r"\d", value)) or bool(re.search(r"[a-z][A-Z]{2}|[A-Z][a-z][A-Z]", value))
    return entropy >= 3.0 and mixed and "/" not in value[:2]
