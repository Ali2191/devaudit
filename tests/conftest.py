import subprocess
from pathlib import Path

import pytest

README = """# Demo

A small project that the tests use. It has to be long enough to count as a real description, so it goes on for a
while: this package adds two numbers, it does so quickly, and it is meant for people who have two numbers and would
like to have one. It works on every system that runs Python, and it needs nothing else to be installed first.

## Install

    pip install demo

## Usage

```python
from demo import add
```
"""

GOOD = {
    "pyproject.toml": '[project]\nname = "demo"\n',
    "README.md": README,
    "LICENSE": "MIT",
    ".gitignore": ".venv/\n__pycache__/\n",
    "demo.py": "def add(a, b):\n    return a + b\n",
    "tests/test_demo.py": "from demo import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n",
}


@pytest.fixture
def make(tmp_path):
    """Writes a project to disk. Start from a good one, and change or remove (None) files."""

    def build(files=None, git=False, good=True) -> Path:
        folder = tmp_path / "project"
        for name, text in {**(GOOD if good else {}), **(files or {})}.items():
            if text is not None:
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / name).write_text(text, encoding="utf-8")
        if git:
            subprocess.run(["git", "init", "-q", str(folder)], check=True)
            subprocess.run(["git", "-C", str(folder), "add", "-A"], check=True)
        return folder

    return build
