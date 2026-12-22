import pytest

from devaudit.checkers import CHECKERS
from devaudit.checkers.imports import unused_imports
from devaudit.checkers.secrets import _key, _named
from devaudit.project import Project


def failed(folder, checker, **options):
    return {check.check_id: check for check in CHECKERS[checker](Project(folder, **options)) if not check.passed}


def test_a_good_project_passes_everything(make):
    folder = make()
    assert {name: failed(folder, name) for name in CHECKERS} == {name: {} for name in CHECKERS}


# structure


@pytest.mark.parametrize(
    ("file", "check_id"),
    [("pyproject.toml", "has-requirements"), (".gitignore", "has-gitignore"), ("LICENSE", "has-license")],
)
def test_missing_files(make, file, check_id):
    assert set(failed(make({file: None}), "structure")) == {check_id}


@pytest.mark.parametrize("name", ["LICENCE", "LICENSE-MIT", "COPYING", "license.txt", "UNLICENSE"])
def test_licence_names(make, name):
    assert not failed(make({"LICENSE": None, name: "text"}), "structure")


@pytest.mark.parametrize("name", ["requirements-dev.txt", "Pipfile", "environment.yml", "setup.py"])
def test_dependency_files(make, name):
    assert not failed(make({"pyproject.toml": None, name: ""}), "structure")


def test_env_example(make):
    folder = make({"backend/.env": "KEY=1", ".gitignore": ".env\n"})
    assert "backend/" in failed(folder, "structure")["has-env-example"].message
    (folder / "backend" / ".env.sample").write_text("KEY=")
    assert not failed(folder, "structure")


def test_committed_environment(make):
    files = {".gitignore": "*.log\n", "venv/pyvenv.cfg": "", "venv/lib/x.py": "import os\n"}
    assert "venv" in failed(make(files, git=True), "structure")["no-venv-committed"].message


def test_ignored_environment_is_fine(make):
    files = {".gitignore": "venv/\n__pycache__/\n", "venv/pyvenv.cfg": "", "__pycache__/a.pyc": ""}
    assert not failed(make(files, git=True), "structure")
    assert not failed(make(files), "structure")


def test_a_folder_called_env_with_code_is_not_an_environment(make):
    assert not failed(make({"env/settings.py": "A = 1\n"}, git=True), "structure")


# secrets. The keys below are made up, and put together here so that no scanner takes them for real ones.

AWS = "AKIA" + "Q7ZP4M2XK9WB3TDN"
GITHUB = "ghp_" + "a8Kd03jfLq9ZxCv7Bn2Mw4Er6Ty1Ui5Op0Sg"
RANDOM = "f3A9" + "kQ27xLm84Zp1"


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        (f'key = "{AWS}"', "AWS access key"),
        (f"TOKEN={GITHUB}", "GitHub token"),
        ("-----BEGIN OPENSSH " + "PRIVATE KEY-----", "private key"),
    ],
)
def test_known_keys(line, kind):
    assert _key(line) == kind


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        (f'API_KEY = "{RANDOM}"', "secret"),
        (f'"client_secret": "{RANDOM}"', "secret"),
        (f'token: str = "{RANDOM}"', "secret"),
        ('DB_PASSWORD = "hunter2!"', "password"),
        ('url = "postgresql://admin:' + 'hunter22@db.acme.io/app"', "database password"),
    ],
)
def test_named_secrets(line, kind):
    assert _named(line, is_env=False) == kind


@pytest.mark.parametrize(
    "line",
    [
        'password = "your_password_here"',
        'API_KEY = "sk-example-0000000000"',
        'password = os.environ["DB_PASSWORD"]',
        'password_field = "new_password"',
        'token = f"{user}:{RANDOM_PART}12345"',
        'token = "${SECRET_TOKEN_123}"',
        'token_pattern = r"[A-Za-z0-9]{20,}"',
        'url = "postgres://postgres:postgres1@localhost/test"',
        'url = f"postgres://{user}:{password}@{host}/app"',
        'help = "The password: must be long"',
    ],
)
def test_things_that_are_not_secrets(line):
    assert _named(line, is_env=False) is None
    assert _key(line) is None


def test_env_files_that_git_tracks_are_read(make):
    files = {".env": f"SECRET_KEY={RANDOM}\n", ".env.example": "SECRET_KEY=\n"}
    found = failed(make(files, git=True), "secrets")
    assert found["hardcoded-secret"].file_path == ".env"


def test_env_files_that_git_ignores_are_not(make):
    files = {".env": f"SECRET_KEY={RANDOM}\n", ".gitignore": ".env\n"}
    assert not failed(make(files, git=True), "secrets")


def test_real_keys_count_in_tests_but_made_up_passwords_do_not(make):
    assert not failed(make({"tests/test_login.py": 'PASSWORD = "hunter2!"\n'}), "secrets")
    assert failed(make({"tests/test_login.py": f'KEY = "{AWS}"\n'}), "secrets")


def test_the_report_never_shows_the_secret(make):
    (check,) = failed(make({"demo.py": f'API_KEY = "{RANDOM}"\n'}), "secrets").values()
    assert RANDOM not in repr(check)
    assert (check.file_path, check.line_number) == ("demo.py", 1)


def test_a_line_can_be_marked_as_fine(make):
    assert not failed(make({"demo.py": f'API_KEY = "{RANDOM}"  # devaudit: ignore\n'}), "secrets")


def test_secrets_cost_40_points_at_most(make):
    code = f'A = "{AWS}"\nB = "{GITHUB}"\nAPI_KEY = "{RANDOM}"\nPASSWORD = "hunter2!"\n'
    checks = CHECKERS["secrets"](Project(make({"demo.py": code})))
    assert len(checks) == 4
    assert sum(check.score_impact for check in checks) == -40


# imports


def unused(source):
    import ast

    return set(unused_imports(ast.parse(source), source))


@pytest.mark.parametrize(
    ("source", "names"),
    [
        ("import os\n", {"os"}),
        ("import os.path\nprint(os)\n", set()),
        ("from a import b as c\n", {"c"}),
        ("import os\nos = 1\n", {"os"}),
        ("def f():\n    import json\n", {"json"}),
        ("import os\n__all__ = ['os']\n", set()),
        ("import os\n__all__ = []\n__all__ += ['os']\n", set()),
        ("from a import b as b\n", set()),
        ("import os  # noqa\n", set()),
        ("import os  # noqa: F401\n", set()),
        ("import os  # noqa: E501\n", {"os"}),
        ("from a import (\n    b,  # noqa: F401\n)\n", set()),
        ("# ruff: noqa: F401\nimport os\n", set()),
        ("from __future__ import annotations\n", set()),
        ("from pathlib import Path\ndef f(a: 'list[Path]'): ...\n", set()),
        ("from pathlib import Path\ndef f() -> 'Path': ...\n", set()),
        ("from pathlib import Path\na: 'Path'\n", set()),
        ("from typing import cast\nfrom a import B\ncast('B', 1)\n", set()),
        ("try:\n    import fast\nexcept ImportError:\n    fast = None\n", set()),
        ("from fixtures import client\ndef view(client): ...\n", set()),
        ("from a import *\n", set()),
    ],
)
def test_unused_imports(source, names):
    assert unused(source) == names


def test_an_import_that_another_file_takes_is_used(make):
    files = {
        "compat.py": "import json\nfrom os import getcwd, sep\n",
        "demo.py": "from compat import getcwd\ngetcwd()\n",
    }
    assert failed(make(files), "imports")["unused-imports"].message == "Never used: json, sep"


def test_syntax_errors_are_reported(make):
    check = failed(make({"demo.py": "def add(:\n"}), "imports")["python-parses"]
    assert (check.file_path, check.line_number, check.score_impact) == ("demo.py", 1, -10)


# naming


@pytest.mark.parametrize(
    "code",
    [
        "class _Private: ...",
        "def __private(): ...",
        "def _(): ...",
        "class V(NodeVisitor):\n    def visit_Name(self): ...",
        "class T(TestCase):\n    def setUp(self): ...",
        "T_co = TypeVar('T_co')",
        "UserId = NewType('UserId', int)",
        "MAX_SIZE = 1\nmax_size = 2\n__version__ = '1'",
        "def größe(): ...",
    ],
)
def test_good_names(make, code):
    assert not failed(make({"demo.py": code}), "naming")


@pytest.mark.parametrize(
    ("code", "check_id"),
    [
        ("def getData(): ...", "function-naming"),
        ("class A:\n    def getData(self): ...", "function-naming"),
        ("def f():\n    def innerOne(): ...", "function-naming"),
        ("class user_manager: ...", "class-naming"),
        ("maxRetries = 3", "constant-naming"),
        ("a, badName = 1, 2", "constant-naming"),
        ("badName: int = 2", "constant-naming"),
    ],
)
def test_bad_names(make, code, check_id):
    check = failed(make({"demo.py": code}), "naming")
    assert set(check) == {check_id}
    assert "demo.py:" in check[check_id].message


def test_a_few_borrowed_names_in_a_big_project_are_fine(make):
    code = "".join(f"def f{n}(): ...\n" for n in range(100)) + "def GetStdHandle(): ...\n"
    assert not failed(make({"demo.py": code}), "naming")


# tests


def test_no_tests(make):
    assert set(failed(make({"tests/test_demo.py": None}), "tests")) == {"has-tests"}


def test_empty_tests(make):
    assert "has-test-functions" in failed(make({"tests/test_demo.py": "import demo\n"}), "tests")


def test_tests_are_found_anywhere(make):
    files = {"tests/test_demo.py": None, "src/demo/tests/unit/test_add.py": "def test_add(): ...\n"}
    assert not failed(make(files), "tests")


def test_django_tests_file(make):
    files = {"tests/test_demo.py": None, "shop/tests.py": "class T:\n    def test_add(self): ...\n"}
    assert not failed(make(files), "tests")


def test_few_tests(make):
    files = {f"part{n}.py": "def run(): ...\n" for n in range(10)}
    assert set(failed(make(files), "tests")) == {"test-to-code-ratio"}


# readme


def test_no_readme(make):
    assert set(failed(make({"README.md": None}), "readme")) == {"has-readme"}


def test_short_readme(make):
    expected = {"readme-has-description", "readme-has-installation", "readme-has-usage"}
    assert set(failed(make({"README.md": "# Demo\n"}), "readme")) == expected


def test_rst_readme(make):
    text = "Demo\n====\n\n" + "word " * 60 + "\n\nInstall\n-------\n\n::\n\n    pip install demo\n\nUsage: run it.\n"
    assert not failed(make({"README.md": None, "README.rst": text}), "readme")
