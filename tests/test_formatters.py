"""Tests for deadcode_py.formatters."""

import json

from deadcode_py.classifier import DeadSymbol
from deadcode_py.formatters import format_github, format_human, format_json


def _dead(name, confidence="high", file="src/a.py", line=10, kind="function"):
    return DeadSymbol(name=name, kind=kind, file=file, lineno=line, confidence=confidence)


def test_human_empty():
    out = format_human([], color=False)
    assert "No dead code" in out


def test_human_lists_symbols_and_summary():
    dead = [_dead("_foo"), _dead("public", confidence="medium")]
    out = format_human(dead, color=False)
    assert "_foo" in out
    assert "public" in out
    assert "2 dead symbols" in out
    assert "1 high" in out
    assert "1 medium" in out


def test_human_no_color_has_no_ansi():
    out = format_human([_dead("_foo")], color=False)
    assert "\x1b[" not in out


def test_json_is_parseable():
    dead = [_dead("_foo", line=42)]
    out = format_json(dead)
    parsed = json.loads(out)
    assert parsed[0]["name"] == "_foo"
    assert parsed[0]["line"] == 42
    assert parsed[0]["confidence"] == "high"


def test_github_high_is_error_medium_is_warning():
    dead = [
        _dead("_priv", confidence="high"),
        _dead("pub", confidence="medium"),
    ]
    out = format_github(dead)
    assert "::error file=" in out
    assert "::warning file=" in out


def test_github_format_contains_line():
    out = format_github([_dead("_foo", line=123)])
    assert "line=123" in out
