# Changelog

## 1.1.0 (22 December 2026)

- The code is now a normal Python package, with 112 tests that run on Linux, macOS and Windows.
- Secrets are looked for in config, JavaScript, shell and other text files too. Known key formats are recognised by shape, and the report never shows the value.
- Files that git ignores are left out, and a project inside a folder called `env` or `venv` is now audited.
- Unused imports: `__all__`, quoted type hints, `# noqa`, optional imports and names that other files import are understood.
- Names: private classes, `visit_Name`, `setUp`, type variables and type aliases are accepted.
- Tests are found anywhere in the project, and files with syntax errors are reported.
- `--format json` prints only JSON, also together with `--output`.
- `--no-color` works for the whole report.
- New: `--exclude`, settings in `pyproject.toml`, `# devaudit: ignore`, and `python -m devaudit`.
- Category scores show how much of each category's points are left.

## 1.0.0

First version.
