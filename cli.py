"""cli.py — Click-based CLI entry point for DevAudit."""
from __future__ import annotations
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn

from devaudit import __version__
from devaudit.engine import run_audit
from devaudit import reporter

console = Console()

CHECKER_CHOICES = click.Choice(
    ["structure", "secrets", "imports", "naming", "tests", "readme"],
    case_sensitive=False,
)


@click.group()
@click.version_option(version=__version__, prog_name="devaudit")
def main() -> None:
    """DevAudit — Python project health checker.

    \b
    Examples:
      devaudit audit .
      devaudit audit /path/to/project --verbose
      devaudit audit . --output report.json
      devaudit audit . --skip secrets --skip imports
      devaudit audit . --min-score 80
    """


@main.command()
@click.argument("path", default=".", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--output", "-o", default=None, type=click.Path(path_type=Path), help="Save JSON report to this path.")
@click.option("--verbose", "-v", is_flag=True, default=False, help="Show passed checks and info findings.")
@click.option("--skip", multiple=True, type=CHECKER_CHOICES, help="Skip a checker by name (repeatable).")
@click.option("--min-score", default=None, type=click.IntRange(0, 100), help="Exit with code 1 if score is below this.")
@click.option("--format", "fmt", default="terminal", type=click.Choice(["terminal", "json"]), help="Output format.")
@click.option("--no-color", is_flag=True, default=False, help="Disable colors (useful for logging/piping).")
def audit(
    path: Path,
    output: Path | None,
    verbose: bool,
    skip: tuple[str, ...],
    min_score: int | None,
    fmt: str,
    no_color: bool,
) -> None:
    """Audit a Python project at PATH (default: current directory)."""
    if no_color:
        global console
        console = Console(no_color=True)

    skip_list = list(skip)

    checkers = [
        ("structure", "Checking project structure"),
        ("secrets",   "Scanning for hardcoded secrets"),
        ("imports",   "Analyzing imports via AST"),
        ("naming",    "Checking naming conventions"),
        ("tests",     "Evaluating test structure"),
        ("readme",    "Reviewing README quality"),
    ]
    active_checkers = [(n, d) for n, d in checkers if n not in skip_list]

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task("[cyan]Scanning project...", total=len(active_checkers))
            for checker_name, description in active_checkers:
                progress.update(task, description=f"[cyan]{description}...")
                progress.advance(task)

        result = run_audit(path, skip=skip_list)

    except PermissionError:
        console.print(f"[red]Error:[/red] Cannot read project at {path}. Check permissions.")
        sys.exit(2)
    except Exception as exc:
        console.print(f"[red]Unexpected error:[/red] {exc}")
        sys.exit(3)

    if fmt == "json":
        reporter.print_json(result)
    else:
        reporter.print_report(result, verbose=verbose)

    if output:
        reporter.export_json(result, output)

    if min_score is not None and result.total_score < min_score:
        console.print(
            f"\n[red]Score {result.total_score} is below minimum threshold {min_score}. Exiting with code 1.[/red]"
        )
        sys.exit(1)

    sys.exit(0)
