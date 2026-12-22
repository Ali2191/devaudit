# DevAudit

One command that tells you whether a Python project is ready to show other people.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

DevAudit looks through a project folder and gives it a score out of 100 and a grade. For each problem it says what is wrong, where, and how to fix it. It reads files only: it never runs your code or uses the network.

## Install

```sh
pip install git+https://github.com/Ali2191/devaudit.git
```

Install it from GitHub as shown. The package named `devaudit` on PyPI is a different project by someone else.

## Use it

```sh
devaudit audit .                          # check the current folder
devaudit audit path/to/project --verbose  # also show what passed
devaudit audit . --output report.json     # save the report
devaudit audit . --skip naming            # leave out a checker
devaudit audit . --min-score 80           # exit with code 1 if below 80
```

`--min-score` makes it useful in CI:

```yaml
- run: pip install git+https://github.com/Ali2191/devaudit.git
- run: devaudit audit . --min-score 80
```

`--format json` prints the report instead of the table, and `--no-color` turns colours off.

## What it checks

| Checker | Looks for | Points lost |
|---|---|---|
| `structure` | Dependency file, README, `.gitignore`, licence, `.env.example`, no committed virtual environment | 5 to 15 each |
| `secrets` | API keys, tokens, passwords, private keys and database URLs in `.py` files | varies |
| `imports` | Imports that are never used | varies |
| `naming` | Function, class and constant names that break PEP 8 | 5 each |
| `tests` | A tests folder, test files, enough of them, pytest or unittest | 3 to 10 each |
| `readme` | A description, install steps and usage | 3 to 5 each |

| Score | 90+ | 75+ | 60+ | 40+ | below 40 |
|---|---|---|---|---|---|
| Grade | A | B | C | D | F |

Exit codes: `0` finished, `1` below `--min-score`, `2` folder not readable, `3` unexpected error.

## Limits

DevAudit checks form, not quality. A good score means the project is tidy, not that the code is correct or secure. Secret detection uses simple patterns and skips the `tests` folder.

## Project layout

```
cli.py        commands and options
engine.py     runs the checkers
checkers/     one file per checker
scorer.py     points and grades
reporter.py   terminal and JSON output
models.py     result types
```

To add a checker, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
