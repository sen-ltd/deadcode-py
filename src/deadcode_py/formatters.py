"""Output formatters: human, json, github."""

from __future__ import annotations

import json
from typing import Iterable

from deadcode_py.classifier import DeadSymbol


# ANSI color helpers (no colorama — dumb codes work on every modern terminal).
_RESET = "\x1b[0m"
_DIM = "\x1b[2m"
_BOLD = "\x1b[1m"
_RED = "\x1b[31m"
_YELLOW = "\x1b[33m"
_BLUE = "\x1b[34m"
_GREEN = "\x1b[32m"


def format_human(dead: Iterable[DeadSymbol], *, color: bool = True) -> str:
    dead = list(dead)
    if not dead:
        return _green("No dead code found.", color)

    lines: list[str] = []
    for sym in dead:
        conf = _conf_tag(sym.confidence, color)
        kind = _dim(f"({_kind_label(sym)})", color)
        loc = _dim(f"{sym.file}:{sym.lineno}", color)
        lines.append(f"{loc}  {conf}  {_bold(sym.display, color)} {kind}")

    high = sum(1 for d in dead if d.confidence == "high")
    medium = sum(1 for d in dead if d.confidence == "medium")
    low = sum(1 for d in dead if d.confidence == "low")
    summary = (
        f"\n{len(dead)} dead symbol{'s' if len(dead) != 1 else ''} found "
        f"({high} high, {medium} medium, {low} low)"
    )
    lines.append(summary)
    lines.append(
        _dim("Run with --allowlist-emit to generate a deadcode.toml to suppress these.", color)
    )
    return "\n".join(lines)


def format_json(dead: Iterable[DeadSymbol]) -> str:
    payload = [
        {
            "file": d.file,
            "line": d.lineno,
            "name": d.display,
            "kind": d.kind,
            "confidence": d.confidence,
        }
        for d in dead
    ]
    return json.dumps(payload, indent=2)


def format_github(dead: Iterable[DeadSymbol]) -> str:
    """GitHub Actions workflow annotations.

    Docs: https://docs.github.com/en/actions/using-workflows/workflow-commands-for-github-actions
    """
    lines: list[str] = []
    for d in dead:
        level = "error" if d.confidence == "high" else "warning"
        msg = f"Dead {d.kind} `{d.display}` ({d.confidence} confidence)"
        # ::error file=FILE,line=LINE::MESSAGE
        lines.append(f"::{level} file={d.file},line={d.lineno}::{msg}")
    return "\n".join(lines)


FORMATTERS = {
    "human": format_human,
    "json": lambda dead, color=True: format_json(dead),  # ignore color
    "github": lambda dead, color=True: format_github(dead),
}


def _kind_label(sym: DeadSymbol) -> str:
    if sym.kind == "method":
        return "method, class member"
    if sym.kind == "function":
        return "function"
    if sym.kind == "class":
        return "class"
    if sym.kind == "var":
        return "module var"
    return sym.kind


def _conf_tag(confidence: str, color: bool) -> str:
    if not color:
        return f"{confidence:7}"
    palette = {"high": _RED, "medium": _YELLOW, "low": _BLUE}
    c = palette.get(confidence, "")
    return f"{c}{confidence:7}{_RESET}"


def _bold(text: str, color: bool) -> str:
    return f"{_BOLD}{text}{_RESET}" if color else text


def _dim(text: str, color: bool) -> str:
    return f"{_DIM}{text}{_RESET}" if color else text


def _green(text: str, color: bool) -> str:
    return f"{_GREEN}{text}{_RESET}" if color else text
