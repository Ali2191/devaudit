"""Prints a report in the terminal, or turns it into JSON."""

from __future__ import annotations

import dataclasses
import json

from rich import box
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from devaudit.models import AuditResult, CheckResult
from devaudit.scorer import grade_for

COLOURS = {"A": "bright_green", "B": "green", "C": "yellow", "D": "red", "F": "bold red"}
VERDICTS = {
    "A": "Ready to show other people.",
    "B": "Nearly there. A few things are worth fixing first.",
    "C": "Fix the points below before you share it.",
    "D": "Start with the critical problems.",
    "F": "Start with the critical problems.",
}
SEVERITIES = {"critical": "red", "warning": "yellow", "info": "cyan"}


def to_json(result: AuditResult) -> str:
    return json.dumps(dataclasses.asdict(result), indent=2, ensure_ascii=False)


def print_report(console: Console, result: AuditResult, verbose: bool = False) -> None:
    colour = COLOURS[result.grade]
    console.print(
        Panel(
            f"[bold]{escape(result.project_path)}[/bold]\n"
            f"{result.python_files_scanned} Python files, {result.lines_of_code} lines\n\n"
            f"Score [{colour}]{result.total_score}/100[/]   Grade [{colour}]{result.grade}[/]\n"
            f"{VERDICTS[result.grade]}",
            title="DevAudit",
            title_align="left",
            border_style="cyan",
            padding=(1, 2),
        )
    )

    table = Table(box=box.SIMPLE, header_style="bold")
    table.add_column("Category")
    table.add_column("Score", justify="right")
    table.add_column("Grade", justify="center")
    for category, score in result.categories.items():
        if score is None:
            table.add_row(category, "[dim]skipped[/]", "")
        else:
            grade = grade_for(score)
            table.add_row(category, f"[{COLOURS[grade]}]{score}[/]", f"[{COLOURS[grade]}]{grade}[/]")
    console.print(table)

    for severity, tint in SEVERITIES.items():
        for check in result.checks:
            if not check.passed and check.severity == severity:
                _print_problem(console, check, tint)

    if verbose:
        for check in result.checks:
            if check.passed:
                console.print(f"[green]passed[/]    {escape(check.title)} [dim]{escape(check.message)}[/]")
        console.print()

    console.print(f"{result.summary['passed']} checks passed, {result.summary['failed']} failed")


def _print_problem(console: Console, check: CheckResult, tint: str) -> None:
    points = f"  [dim]{check.score_impact} points[/]" if check.score_impact else ""
    console.print(f"[{tint}]{check.severity:<8}[/]  [bold]{escape(check.title)}[/]{points}")
    where = f"{check.file_path}:{check.line_number}" if check.line_number else check.file_path
    if where:
        console.print(f"          [dim]{escape(where)}[/]", soft_wrap=True)
    console.print(f"          {escape(check.message)}", soft_wrap=True)
    console.print(f"          [cyan]{escape(check.suggestion)}[/]\n", soft_wrap=True)
