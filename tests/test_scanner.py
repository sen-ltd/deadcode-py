"""Tests for deadcode_py.scanner."""

from pathlib import Path

from deadcode_py.scanner import iter_python_files, read_sources


def test_iter_python_files_finds_fixture_project():
    root = Path(__file__).parent / "fixtures" / "sample_project"
    files = {p.name for p in iter_python_files([root])}
    assert "used.py" in files
    assert "unused.py" in files
    assert "mixed.py" in files


def test_iter_python_files_skips_non_py(tmp_path: Path):
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "b.txt").write_text("hi\n")
    (tmp_path / "c.pyc").write_text("junk\n")
    files = {p.name for p in iter_python_files([tmp_path])}
    assert files == {"a.py"}


def test_iter_python_files_excludes_venv_by_default(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("x = 1\n")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "site.py").write_text("x = 1\n")
    files = [p.name for p in iter_python_files([tmp_path])]
    assert "main.py" in files
    assert "site.py" not in files


def test_iter_python_files_explicit_exclude(tmp_path: Path):
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "b.py").write_text("x = 1\n")
    files = {p.name for p in iter_python_files([tmp_path], exclude=["*/b.py"])}
    assert files == {"a.py"}


def test_iter_python_files_accepts_single_file():
    root = Path(__file__).parent / "fixtures" / "with_all.py"
    files = list(iter_python_files([root]))
    assert len(files) == 1 and files[0].name == "with_all.py"


def test_read_sources_yields_text(tmp_path: Path):
    p = tmp_path / "a.py"
    p.write_text("def f(): return 1\n", encoding="utf-8")
    out = list(read_sources([p]))
    assert len(out) == 1
    assert out[0][1].startswith("def f")


def test_read_sources_skips_binary_garbage(tmp_path: Path):
    good = tmp_path / "good.py"
    good.write_text("x = 1\n")
    bad = tmp_path / "bad.py"
    bad.write_bytes(b"\xff\xfe\x00\x00not-utf8-\xe9\xe8\xe7")
    out = list(read_sources([good, bad]))
    assert len(out) == 1
    assert out[0][0].endswith("good.py")
