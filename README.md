# DevAudit

One command that tells you whether a Python project is ready to show other people.

[![CI](https://github.com/Ali2191/devaudit/actions/workflows/ci.yml/badge.svg)](https://github.com/Ali2191/devaudit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

DevAudit looks through a project folder and gives it a score out of 100 and a grade. For each problem it says what is wrong, where, and how to fix it. It only reads files: it never runs your code or uses the network.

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
devaudit audit . --format json            # print JSON for another program
devaudit audit . --skip naming            # leave out a checker
devaudit audit . --exclude "docs/*"       # leave out files
devaudit audit . --min-score 80           # exit with code 1 if below 80
```

A problem looks like this:

```
warning   Unused imports in views.py  -3 points
          shop/views.py:4
          Never used: json
          Remove them by hand, or with `ruff check --select F401 --fix shop/views.py`.
```

To run it on every push with GitHub Actions:

```yaml
- run: pip install git+https://github.com/Ali2191/devaudit.git
- run: devaudit audit . --min-score 80
```

You can keep the settings in `pyproject.toml`:

```toml
[tool.devaudit]
min-score = 80
skip = ["naming"]
exclude = ["docs/*"]
```

## What it checks

| Checker | Looks for | Points |
|---|---|---|
| `structure` | Dependency file (15), virtual environment or cache in the project (12), `.gitignore` (8), `.env.example` when there is a `.env` (7), licence (5) | up to 47 |
| `secrets` | Passwords, API keys, tokens, private keys and database addresses with a password | 20 for each kind, up to 40 |
| `imports` | Files that Python cannot parse (10), imports that are never used (3 per file, up to 15) | up to 25 |
| `naming` | Function, class and module variable names that break PEP 8 | 5 each |
| `tests` | Test files (18), test functions in them (8), enough of them for the size of the project (5) | up to 31 |
| `readme` | A README (10) with a description (5), install steps (4) and an example (3) | up to 22 |

| Score | 90+ | 75+ | 60+ | 40+ | below 40 |
|---|---|---|---|---|---|
| Grade | A | B | C | D | F |

In a git repository DevAudit looks at the files git would commit, so ignored files never count. Elsewhere it leaves out virtual environments, caches and `node_modules`.

The secrets checker knows the key formats of AWS, Anthropic, GitHub, GitLab, Google, OpenAI, PyPI, SendGrid, Slack and Stripe, and looks at the value of anything named `password`, `token`, `api_key` and so on. It reports the line and never prints the value. Made-up passwords in tests are fine, real keys are not. If a line is fine as it is, add `# devaudit: ignore` to it.

The score is about how a project looks from the outside. For bugs and security holes in the code itself, add a tool made for that, such as [VibeGuard](https://github.com/Ali2191/vibeguard).

Exit codes: `0` finished, `1` below the minimum score, `2` a wrong option, a folder without Python files, or a report that could not be saved.

## Project layout

```
devaudit/
  cli.py        the command and its options
  engine.py     runs the checkers
  project.py    finds and reads the files
  checkers/     one file per checker
  scorer.py     points and grades
  reporter.py   terminal and JSON output
  models.py     result types
tests/
```

What changed in each version is in [CHANGELOG.md](CHANGELOG.md). To add a checker, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
