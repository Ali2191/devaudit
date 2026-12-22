# Contributing to DevAudit

Bug reports and small pull requests are welcome. For a larger change, open an issue first so we can agree on it.

## Set up

```sh
git clone https://github.com/Ali2191/devaudit.git
cd devaudit
python3 -m venv .venv && source .venv/bin/activate
pip install .
```

## Before you open a pull request

There is no test suite yet, and adding one is a good first contribution. Run `devaudit audit .` on this repository and on another project, and check that the output makes sense.

Keep each pull request to one change, and say in plain words what it does and how you tested it. Never commit real keys, tokens or personal data, including in test files.

## Adding a checker

1. Create `checkers/yourcheck.py` with a `run(project_path)` function that returns a list of `CheckResult`.
2. Register it in `checker_map` in `engine.py`, and in `CHECKER_CHOICES` and `checkers` in `cli.py`.
3. Use one of the existing categories (Structure, Security, Quality, Testing, Docs), so it counts in the category scores.
