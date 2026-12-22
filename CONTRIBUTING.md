# Contributing to DevAudit

Bug reports and small pull requests are welcome. For a larger change, open an issue first so we can agree on it.

## Set up

```sh
git clone https://github.com/Ali2191/devaudit.git
cd devaudit
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Before you open a pull request

```sh
ruff check .
pytest
devaudit audit .
```

Add a test for what you changed. `tests/conftest.py` has a `make` helper that writes a small project to disk with the files you give it.

Keep each pull request to one change, and say in plain words what it does and how you tested it. Never commit real keys, tokens or personal data, including in test files.

## Adding a checker

1. Create `devaudit/checkers/yourcheck.py` with a `run(project)` function that returns a list of `CheckResult`. `project.files`, `project.text(name)` and `project.tree(name)` give you the files.
2. Add it to `CHECKERS` in `devaudit/checkers/__init__.py`. The command and its `--skip` option pick it up from there.
3. Use one of the categories in `scorer.py`, and set `max_points` so the category score is right.
