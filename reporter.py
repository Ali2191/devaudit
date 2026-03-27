"""reporter.py — Rich terminal output and JSON export."""
from __future__ import annotations
import dataclasses
import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich import box

from devaudit.models import AuditResult, CheckResult

console = Console()

_GRADE_COLORS = {
    "A": "bright_green",
    "B": "green",
    "C": "yellow",
    "D": "red",
    "F": "bold red",
}

_GRADE_MESSAGES = {
    "A": "This project is in excellent shape. 🚀",
    "B": "Looking good! A few improvements would make this production-ready.",
    "C": "Several issues need attention before this project is shareable.",
    "D": "Significant issues found. Address criticals before publishing.",
    "F": "This project needs substantial work. Start with the critical issues.",
}

_CATEGORIES = ["Structure", "Security", "Quality", "Testing", "Docs"]


def _score_bar(score: int, width: int = 30) -> str:
    """Build a simple ASCII progress bar."""
    filled = int((score / 100) * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {score}%"


def print_report(result: AuditResult, verbose: bool = False) -> None:
    """Print the full audit report to the terminal using Rich."""

    # ① HEADER
    header_text = (
        f"[bold]Project:[/bold] {result.project_path}\n"
        f"[bold]Scanned:[/bold] {result.timestamp}\n"
        f"[bold]Files:[/bold]   {result.python_files_scanned} Python files · {result.lines_of_code} lines of code"
    )
    console.print(Panel(
        header_text,
        title="[bold cyan]DevAudit — Python Project Health Report[/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    ))

    # ② SCORE DISPLAY
    color = _GRADE_COLORS.get(result.grade, "white")
    score_text = Text()
    score_text.append(f"\n  Score: ", style="bold")
    score_text.append(f"{result.total_score} / 100", style=f"bold {color}")
    score_text.append(f"    Grade: ", style="bold")
    score_text.append(f"{result.grade}", style=f"bold {color}")
    score_text.append(f"\n\n  {_score_bar(result.total_score)}\n", style=color)
    console.print(score_text)

    # ③ CATEGORY SCORES TABLE
    table = Table(
        title="Category Breakdown",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold magenta",
        border_style="dim",
        padding=(0, 1),
    )
    table.add_column("Category", style="bold", min_width=12)
    table.add_column("Score", justify="right", min_width=6)
    table.add_column("Grade", justify="center", min_width=6)
    table.add_column("Status", justify="center", min_width=6)

    for cat in _CATEGORIES:
        cat_score = result.categories.get(cat, 100)
        cat_grade = _grade_from_score(cat_score)
        cat_color = _GRADE_COLORS.get(cat_grade, "white")
        status = f"[green]✓[/green]" if cat_score >= 75 else f"[red]✗[/red]"
        table.add_row(
            cat,
            f"[{cat_color}]{cat_score}[/{cat_color}]",
            f"[{cat_color}]{cat_grade}[/{cat_color}]",
            status,
        )
    console.print(table)
    console.print()

    # ④ ISSUES SECTION
    failed = [c for c in result.checks if not c.passed]
    criticals = [c for c in failed if c.severity == "critical"]
    warnings = [c for c in failed if c.severity == "warning"]
    infos = [c for c in failed if c.severity == "info"]

    if criticals:
        console.print(Rule("[red]Critical Issues[/red]", style="red"))
        for check in criticals:
            _print_issue(check, "red", "● CRITICAL")

    if warnings:
        console.print(Rule("[yellow]Warnings[/yellow]", style="yellow"))
        for check in warnings:
            _print_issue(check, "yellow", "⚠ WARNING")

    if verbose and infos:
        console.print(Rule("[dim]Info[/dim]", style="dim"))
        for check in infos:
            _print_issue(check, "dim", "ℹ INFO")

    # ⑤ PASSED CHECKS (verbose only)
    if verbose:
        passed_checks = [c for c in result.checks if c.passed]
        if passed_checks:
            console.print()
            passed_table = Table(
                title="✅ Passed Checks",
                box=box.SIMPLE,
                header_style="bold green",
                border_style="dim",
            )
            passed_table.add_column("Check", style="dim")
            passed_table.add_column("Category", style="dim")
            for check in passed_checks:
                passed_table.add_row(f"✓ {check.title}", check.category)
            console.print(passed_table)

    # ⑥ SUMMARY FOOTER
    console.print()
    console.print(Rule(style="dim"))
    s = result.summary
    console.print(
        f"  [green]{s['passed']} passed[/green] · "
        f"[red]{s['failed']} failed[/red] · "
        f"[yellow]{s['warnings']} warnings[/yellow]"
    )
    rec = _GRADE_MESSAGES.get(result.grade, "")
    color = _GRADE_COLORS.get(result.grade, "white")
    console.print(f"  [{color}]{rec}[/{color}]\n")


def _print_issue(check: CheckResult, color: str, label: str) -> None:
    """Print a single issue as a Rich Panel."""
    body = f"[bold]{check.title}[/bold]\n{check.message}"
    if check.file_path:
        loc = f"{check.file_path}"
        if check.line_number:
            loc += f":{check.line_number}"
        body += f"\n[dim]📁 {loc}[/dim]"
    if check.suggestion:
        body += f"\n[cyan]💡 {check.suggestion}[/cyan]"
    console.print(Panel(body, border_style=color, title=f"[{color}]{label}[/{color}]", padding=(0, 1)))


def export_json(result: AuditResult, output_path: Path) -> None:
    """Export audit result as a pretty-printed JSON file."""
    data = dataclasses.asdict(result)
    output_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    console.print(f"\n[green]✅ Report saved to {output_path}[/green]")


def print_json(result: AuditResult) -> None:
    """Print audit result as JSON directly to stdout."""
    data = dataclasses.asdict(result)
    console.print_json(json.dumps(data, indent=2))


def _grade_from_score(score: int) -> str:
    """Return grade letter from a score."""
    if score >= 90: return "A"
    if score >= 75: return "B"
    if score >= 60: return "C"
    if score >= 40: return "D"
    return "F"
