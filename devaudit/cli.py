"""The devaudit command."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import click
from rich.console import Console

from devaudit import __version__, reporter
from devaudit.checkers import CHECKERS
from devaudit.engine import NoPythonError, run_audit

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


@click.group()
@click.version_option(version=__version__, prog_name="devaudit")
def main() -> None:
    """Check the health of a Python project and give it a score out of 100.

    \b
    devaudit audit .
    devaudit audit path/to/project --verbose
    devaudit audit . --output report.json
    devaudit audit . --min-score 80
    """
    for stream in (sys.stdout, sys.stderr):
        # Consoles that cannot show a character get a stand-in for it, so the report always comes out.
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


@main.command()
@click.argument("path", default=".", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--output", "-o", type=click.Path(dir_okay=False, path_type=Path), help="Save the report as JSON here.")
@click.option("--verbose", "-v", is_flag=True, help="Also show the checks that passed.")
@click.option("--skip", multiple=True, type=click.Choice(list(CHECKERS)), help="Leave out a checker. Can be repeated.")
@click.option("--exclude", multiple=True, metavar="PATTERN", help="Leave out files, such as 'docs/*'. Can be repeated.")
@click.option("--min-score", type=click.IntRange(0, 100), help="Exit with code 1 if the score is lower.")
@click.option("--format", "fmt", default="terminal", type=click.Choice(["terminal", "json"]), help="How to print it.")
@click.option("--no-color", is_flag=True, help="Print without colours.")
def audit(
    path: Path,
    output: Path | None,
    verbose: bool,
    skip: tuple[str, ...],
    exclude: tuple[str, ...],
    min_score: int | None,
    fmt: str,
    no_color: bool,
) -> None:
    """Audit the Python project at PATH (the current folder if you leave it out)."""
    settings = _settings(path)
    if min_score is None:
        min_score = settings["min-score"]
    # Notes go to stderr, so that `--format json` can be piped into another program.
    notes = Console(stderr=True, no_color=no_color)
    try:
        result = run_audit(path, skip={*skip, *settings["skip"]}, exclude=[*exclude, *settings["exclude"]])
    except (NoPythonError, PermissionError) as error:
        notes.print(str(error), style="red", markup=False)
        sys.exit(2)

    if fmt == "json":
        click.echo(reporter.to_json(result))
    else:
        reporter.print_report(Console(no_color=no_color, highlight=False), result, verbose=verbose)

    if output:
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(reporter.to_json(result) + "\n", encoding="utf-8")
        except OSError as error:
            notes.print(f"Could not save the report: {error}", style="red", markup=False)
            sys.exit(2)
        notes.print(f"Report saved to {output}", markup=False)

    if min_score is not None and result.total_score < min_score:
        notes.print(f"The score is {result.total_score}, below the minimum of {min_score}.", style="red")
        sys.exit(1)


def _settings(path: Path) -> dict[str, Any]:
    """Read [tool.devaudit] from the project's pyproject.toml."""
    settings: dict[str, Any] = {"skip": [], "exclude": [], "min-score": None}
    try:
        table = tomllib.loads((path / "pyproject.toml").read_text(encoding="utf-8")).get("tool", {}).get("devaudit", {})
    except (OSError, ValueError):
        return settings
    kinds = {"skip": list, "exclude": list, "min-score": int}
    for key, value in table.items():
        if key not in kinds or not isinstance(value, kinds[key]):
            raise click.UsageError(f"[tool.devaudit] in pyproject.toml has a setting that DevAudit cannot use: {key}")
        settings[key] = value
    unknown = set(settings["skip"]) - set(CHECKERS)
    if unknown:
        raise click.UsageError(f"[tool.devaudit] skips a checker that does not exist: {', '.join(sorted(unknown))}")
    return settings
