"""The checkers. Each one has a `run(project)` function that returns a list of CheckResult."""

from devaudit.checkers import imports, naming, readme, secrets, structure, tests

CHECKERS = {
    "structure": structure.run,
    "secrets": secrets.run,
    "imports": imports.run,
    "naming": naming.run,
    "tests": tests.run,
    "readme": readme.run,
}
