import json
import subprocess
import sys

import pytest
from click.testing import CliRunner

from devaudit import __version__
from devaudit.cli import main
from devaudit.engine import run_audit


def run(*arguments):
    return CliRunner().invoke(main, ["audit", *map(str, arguments)])


def test_good_project(make):
    result = run(make())
    assert result.exit_code == 0, result.output
    assert "Score 100/100   Grade A" in result.stdout
    assert "0 failed" in result.stdout


def test_problems_are_listed_with_their_place(make):
    result = run(make({"[red]odd.py": "import os\n"}))
    assert "[red]odd.py:1" in result.stdout
    assert "-3 points" in result.stdout
    assert "Score 97/100" in result.stdout


def test_verbose_shows_what_passed(make):
    folder = make()
    assert "No unused imports" not in run(folder).stdout
    assert "No unused imports" in run(folder, "--verbose").stdout


def test_json_is_clean_even_with_every_other_option(make, tmp_path):
    saved = tmp_path / "new" / "report.json"
    result = run(make({"LICENSE": None}), "--format", "json", "--output", saved, "--min-score", 100)
    assert result.exit_code == 1
    report = json.loads(result.stdout)
    assert report["total_score"] == 95
    assert report["categories"]["Structure"] == 89
    assert json.loads(saved.read_text(encoding="utf-8")) == report
    assert "below the minimum of 100" in result.stderr


def test_min_score(make):
    folder = make({"LICENSE": None})
    assert run(folder, "--min-score", 95).exit_code == 0
    assert run(folder, "--min-score", 96).exit_code == 1


def test_skip(make):
    result = run(make({"tests/test_demo.py": None}), "--skip", "tests")
    assert "Score 100/100" in result.stdout
    assert "skipped" in result.stdout


def test_no_color(make):
    assert "\x1b[" not in run(make(), "--no-color").stdout


def test_folder_without_python(tmp_path):
    result = run(tmp_path)
    assert result.exit_code == 2
    assert "no Python files" in result.stderr.replace("\n", " ")


def test_settings_in_pyproject(make):
    toml = '[tool.devaudit]\nmin-score = 100\nskip = ["naming"]\nexclude = ["old/*"]\n'
    folder = make({"pyproject.toml": toml, "old/a.py": "import os\n", "badName.py": "badName = 1\n"})
    assert run(folder).exit_code == 0
    (folder / "LICENSE").unlink()
    assert run(folder).exit_code == 1
    assert run(folder, "--min-score", 50).exit_code == 0


@pytest.mark.parametrize("line", ['skip = ["nothing"]', "min-score = 'high'", "maximum = 3"])
def test_wrong_settings_are_explained(make, line):
    result = run(make({"pyproject.toml": f"[tool.devaudit]\n{line}\n"}))
    assert result.exit_code == 2
    assert "tool.devaudit" in result.stderr


def test_categories_show_how_much_is_left(make):
    result = run_audit(make({"README.md": None, "tests/test_demo.py": None}))
    assert result.categories["Docs"] == 0
    assert result.categories["Testing"] == 0
    assert result.categories["Quality"] == 100
    assert result.total_score == 72
    assert result.grade == "C"


@pytest.mark.parametrize("encoding", ["utf-8", "ascii", "cp1252"])
def test_runs_as_a_module_in_any_console(make, encoding):
    done = subprocess.run(
        [sys.executable, "-m", "devaudit", "audit", str(make({"größe.py": "import os\n"}))],
        capture_output=True, env={**__import__("os").environ, "PYTHONIOENCODING": encoding}, check=False,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    assert b"97/100" in done.stdout


def test_version():
    assert __version__ in CliRunner().invoke(main, ["--version"]).output
