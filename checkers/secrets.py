"""secrets.py — Regex-based hardcoded secret detection."""
from __future__ import annotations
import re
from pathlib import Path
from devaudit.models import CheckResult

SECRET_PATTERNS: dict[str, str] = {
    "api_key":        r'(api[_-]?key|apikey)\s*=\s*["\'][^"\']{8,}["\']',
    "secret_key":     r'(secret[_-]?key|secretkey)\s*=\s*["\'][^"\']{8,}["\']',
    "password":       r'(password|passwd|pwd)\s*=\s*["\'][^"\']{4,}["\']',
    "token":          r'(token|auth[_-]?token|access[_-]?token)\s*=\s*["\'][^"\']{8,}["\']',
    "aws_key":        r'AKIA[0-9A-Z]{16}',
    "github_token":   r'ghp_[a-zA-Z0-9]{36}',
    "openai_key":     r'sk-[a-zA-Z0-9]{32,}',
    "anthropic_key":  r'sk-ant-[a-zA-Z0-9\-]{32,}',
    "private_key":    r'-----BEGIN (RSA |EC )?PRIVATE KEY-----',
    "database_url":   r'(database[_-]?url|db[_-]?url)\s*=\s*["\'][^"\']{10,}["\']',
    "connection_str": r'(mongodb|postgresql|mysql|sqlite):\/\/[^\s"\']{8,}',
}

_COMPILED = {k: re.compile(v, re.IGNORECASE) for k, v in SECRET_PATTERNS.items()}

_EXCLUSION_TERMS = {"example", "placeholder", "your_", "xxx", "..."}
_SKIP_SUFFIXES = {".example", ".sample", ".template"}
_SKIP_DIRS = {"tests", "test"}


def _should_skip_file(path: Path, project_path: Path | None = None) -> bool:
    """Return True if this file should be excluded from secret scanning."""
    if path.name == ".env.example":
        return True
    if path.suffix in _SKIP_SUFFIXES:
        return True
    if any(part in {"venv", ".venv", "env", "__pycache__", ".git"} for part in path.parts):
        return True
    if project_path:
        try:
            rel_parts = path.relative_to(project_path).parts
            if rel_parts and rel_parts[0] in _SKIP_DIRS:
                return True
        except ValueError:
            pass
    return False


def _is_exclusion_line(line: str) -> bool:
    """Return True if this line looks like a placeholder/example."""
    lower = line.lower()
    return any(term in lower for term in _EXCLUSION_TERMS)


def run(project_path: Path) -> list[CheckResult]:
    """Scan all .py files for hardcoded secrets."""
    findings: list[CheckResult] = []
    secret_types_found: set[str] = set()
    total_deduction = 0

    skip_dirs = {"venv", ".venv", "env", "__pycache__", ".git"}

    for py_file in project_path.rglob("*.py"):
        if any(part in skip_dirs for part in py_file.parts):
            continue
        if _should_skip_file(py_file, project_path):
            continue
        try:
            lines = py_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue

        for lineno, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if _is_exclusion_line(stripped):
                continue
            for secret_type, pattern in _COMPILED.items():
                if pattern.search(stripped):
                    if total_deduction < 40:
                        deduction = -20 if secret_type not in secret_types_found else 0
                        total_deduction += abs(deduction)
                        secret_types_found.add(secret_type)
                        findings.append(CheckResult(
                            check_id=f"hardcoded-{secret_type}",
                            category="Security",
                            severity="critical",
                            passed=False,
                            title=f"Hardcoded {secret_type.replace('_', ' ')} detected",
                            message=f"Potential {secret_type.replace('_', ' ')} found in {py_file.name}:{lineno}",
                            suggestion="Move secrets to environment variables. Use python-dotenv and a .env file.",
                            file_path=str(py_file),
                            line_number=lineno,
                            score_impact=deduction,
                        ))

    if not findings:
        findings.append(CheckResult(
            check_id="no-hardcoded-secrets",
            category="Security",
            severity="info",
            passed=True,
            title="No hardcoded secrets detected",
            message="No obvious hardcoded secrets found in .py files.",
            suggestion="",
            score_impact=0,
        ))

    return findings
