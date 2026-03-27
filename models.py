"""models.py — Shared dataclasses (no internal imports to avoid circular deps)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass
class CheckResult:
    """Represents the result of a single health check."""
    check_id: str
    category: str
    severity: str
    passed: bool
    title: str
    message: str
    suggestion: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    score_impact: int = 0


@dataclass
class AuditResult:
    """Complete audit result for a Python project."""
    project_path: str
    timestamp: str
    total_score: int
    grade: str
    checks: list[CheckResult]
    summary: dict
    categories: dict
    python_files_scanned: int
    lines_of_code: int
