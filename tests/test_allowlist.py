"""Tests for deadcode_py.allowlist."""

from pathlib import Path

from deadcode_py.allowlist import AllowEntry, apply_allowlist, emit_allowlist, load_allowlist
from deadcode_py.classifier import DeadSymbol


def _dead(name, file="mod.py", kind="function", parent=""):
    return DeadSymbol(name=name, kind=kind, file=file, lineno=1, confidence="high", parent=parent)


def test_load_allowlist(tmp_path: Path):
    p = tmp_path / "deadcode.toml"
    p.write_text(
        '[[allow]]\nname = "_foo"\nreason = "reflection"\n\n'
        '[[allow]]\nname = "Bar.m"\nfile = "x.py"\n'
    )
    entries = load_allowlist(p)
    assert len(entries) == 2
    assert entries[0].name == "_foo"
    assert entries[0].reason == "reflection"
    assert entries[1].file == "x.py"


def test_load_allowlist_empty(tmp_path: Path):
    p = tmp_path / "deadcode.toml"
    p.write_text("# no entries\n")
    assert load_allowlist(p) == []


def test_load_allowlist_skips_invalid_entries(tmp_path: Path):
    p = tmp_path / "deadcode.toml"
    p.write_text('[[allow]]\nreason = "no name"\n\n[[allow]]\nname = "ok"\n')
    entries = load_allowlist(p)
    assert len(entries) == 1
    assert entries[0].name == "ok"


def test_apply_allowlist_filters_by_name():
    dead = [_dead("_foo"), _dead("_bar")]
    out = apply_allowlist(dead, [AllowEntry(name="_foo")])
    assert [d.name for d in out] == ["_bar"]


def test_apply_allowlist_filters_by_name_and_file():
    dead = [_dead("_foo", file="a.py"), _dead("_foo", file="b.py")]
    out = apply_allowlist(dead, [AllowEntry(name="_foo", file="a.py")])
    # Only the a.py match is suppressed.
    assert [d.file for d in out] == ["b.py"]


def test_apply_allowlist_matches_method_display_name():
    dead = [_dead("format_v2", kind="method", parent="UserRequest")]
    out = apply_allowlist(dead, [AllowEntry(name="UserRequest.format_v2")])
    assert out == []


def test_emit_allowlist_contains_each_symbol():
    dead = [_dead("_foo"), _dead("_bar")]
    text = emit_allowlist(dead)
    assert "_foo" in text
    assert "_bar" in text
    # Two [[allow]] blocks at start of line, plus the header may mention [[allow]] in prose.
    assert text.count("\n[[allow]]") + text.startswith("[[allow]]") >= 2
