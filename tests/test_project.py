import sys

from devaudit.project import Project


def test_a_project_inside_a_folder_called_env(make, tmp_path):
    folder = make()
    moved = tmp_path / "env" / "project"
    moved.parent.mkdir()
    folder.rename(moved)
    assert Project(moved).python_files == ["demo.py", "tests/test_demo.py"]


def test_environments_and_caches_are_left_out(make):
    files = {"venv/a.py": "", "myenv/pyvenv.cfg": "", "myenv/b.py": "", "node_modules/c.py": "", ".tox/d.py": ""}
    assert Project(make(files)).python_files == ["demo.py", "tests/test_demo.py"]


def test_git_decides_what_belongs_to_the_project(make):
    folder = make({".gitignore": "generated/\n", "generated/a.py": "", "new.py": ""}, git=True)
    (folder / "later.py").write_text("")
    assert Project(folder).python_files == ["demo.py", "later.py", "new.py", "tests/test_demo.py"]


def test_exclude(make):
    folder = make({"docs/conf.py": "", "docs/deep/x.py": "", "old_a.py": ""})
    assert Project(folder, ["docs/", "old_*"]).python_files == ["demo.py", "tests/test_demo.py"]


def test_files_that_are_not_text(make):
    folder = make()
    (folder / "binary.py").write_bytes(b"\0\1")
    (folder / "bom.py").write_bytes(b"\xef\xbb\xbfa = 1\n")
    project = Project(folder)
    assert project.text("binary.py") is None
    assert project.text("bom.py").strip() == "a = 1"
    assert len(project.parsed()) == 4


def test_file_names_that_are_hard_to_print(make):
    name = "naïve [red] file.py"
    assert name in Project(make({name: ""}, git=sys.platform != "darwin")).files
