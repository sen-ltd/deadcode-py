"""End-to-end CLI tests via the main() function."""

import json
from pathlib import Path

import pytest

from deadcode_py.cli import main


FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE = FIXTURES / "sample_project"


def test_cli_finds_dead_code_in_sample_project_nonzero_exit(capsys):
    rc = main([str(SAMPLE), "--no-color", "--min-confidence", "high"])
    out = capsys.readouterr().out
    assert rc == 1
    assert "_build_old_payload" in out
    assert "_parse_v1_header" in out


def test_cli_exit_0_on_clean_fixture(tmp_path, capsys):
    # A file where nothing is dead.
    (tmp_path / "ok.py").write_text('def f(): return 1\nprint(f())\n')
    rc = main([str(tmp_path), "--no-color"])
    assert rc == 0


def test_cli_json_output_is_valid(capsys):
    rc = main([str(SAMPLE), "--no-color", "--format", "json", "--min-confidence", "high"])
    out = capsys.readouterr().out
    assert rc == 1
    data = json.loads(out)
    names = {d["name"] for d in data}
    assert "_build_old_payload" in names


def test_cli_github_format_has_annotation_prefix(capsys):
    rc = main([str(SAMPLE), "--format", "github", "--min-confidence", "high"])
    out = capsys.readouterr().out
    assert rc == 1
    assert "::error file=" in out


def test_cli_min_confidence_low_reports_method(capsys):
    rc = main([str(SAMPLE), "--no-color", "--min-confidence", "low"])
    out = capsys.readouterr().out
    assert rc == 1
    # Low surfaces the method from mixed.py.
    assert "format_v2" in out


def test_cli_min_confidence_medium_excludes_methods(capsys):
    rc = main([str(SAMPLE), "--no-color", "--min-confidence", "medium"])
    out = capsys.readouterr().out
    assert "format_v2" not in out


def test_cli_allowlist_suppresses(tmp_path, capsys):
    allow = tmp_path / "deadcode.toml"
    allow.write_text(
        '[[allow]]\nname = "_build_old_payload"\n'
        '[[allow]]\nname = "_parse_v1_header"\n'
        '[[allow]]\nname = "_helper_dead"\n'
    )
    rc = main([
        str(SAMPLE),
        "--no-color",
        "--allowlist",
        str(allow),
        "--min-confidence",
        "high",
    ])
    out = capsys.readouterr().out
    # All high-confidence findings are allowlisted → clean exit.
    assert "_build_old_payload" not in out
    assert rc == 0


def test_cli_allowlist_missing_file_returns_2(tmp_path, capsys):
    rc = main([str(SAMPLE), "--allowlist", str(tmp_path / "nope.toml"), "--no-color"])
    assert rc == 2


def test_cli_allowlist_emit_returns_0_and_prints_toml(capsys):
    rc = main([
        str(SAMPLE),
        "--no-color",
        "--min-confidence",
        "high",
        "--allowlist-emit",
    ])
    out = capsys.readouterr().out
    assert rc == 0
    assert "[[allow]]" in out
    assert "_build_old_payload" in out


def test_cli_with_all_fixture_hides_exported_name(capsys):
    rc = main([str(FIXTURES / "with_all.py"), "--no-color", "--min-confidence", "medium"])
    out = capsys.readouterr().out
    assert "exported_public" not in out
    assert "not_exported" in out


def test_cli_with_decorators_fixture_hides_routed_functions(capsys):
    rc = main([
        str(FIXTURES / "with_decorators.py"),
        "--no-color",
        "--min-confidence",
        "medium",
    ])
    out = capsys.readouterr().out
    assert "hello" not in out
    assert "bye" not in out


def test_cli_help_has_program_name(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    out = capsys.readouterr().out
    assert "deadcode-py" in out
