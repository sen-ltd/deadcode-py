"""Command-line entry point for deadcode-py."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from deadcode_py import __version__
from deadcode_py.allowlist import apply_allowlist, emit_allowlist, load_allowlist
from deadcode_py.analyzer import analyze_many
from deadcode_py.classifier import DEFAULT_USED_DECORATORS, classify
from deadcode_py.formatters import FORMATTERS
from deadcode_py.scanner import iter_python_files, read_sources


_CONFIDENCE_ORDER = {"high": 3, "medium": 2, "low": 1}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="deadcode-py",
        description="AST-based dead-code detector for Python with confidence tiers.",
    )
    p.add_argument("paths", nargs="+", help="Files or directories to scan.")
    p.add_argument(
        "--min-confidence",
        choices=["high", "medium", "low"],
        default="high",
        help="Only report symbols at or above this confidence (default: high).",
    )
    p.add_argument(
        "--format",
        choices=list(FORMATTERS.keys()),
        default="human",
        help="Output format (default: human).",
    )
    p.add_argument("--include", action="append", default=[], metavar="GLOB")
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB")
    p.add_argument(
        "--allowlist",
        metavar="PATH",
        default=None,
        help="Path to a deadcode.toml allowlist file.",
    )
    p.add_argument(
        "--allowlist-emit",
        action="store_true",
        help="Print a starter deadcode.toml for the current findings and exit 0.",
    )
    p.add_argument(
        "--used-decorator",
        action="append",
        default=[],
        metavar="NAME",
        help="Treat functions decorated with NAME as used (repeatable).",
    )
    p.add_argument("--no-color", action="store_true")
    p.add_argument("--version", action="version", version=f"deadcode-py {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    # --- discover files ------------------------------------------------------
    files = list(iter_python_files(args.paths, include=args.include, exclude=args.exclude))
    sources = list(read_sources(files))
    analyses = analyze_many(sources)

    # --- build decorator policy ---------------------------------------------
    used_decorators = DEFAULT_USED_DECORATORS | frozenset(args.used_decorator)

    # --- classify ------------------------------------------------------------
    dead = classify(analyses, used_decorators=used_decorators)

    # --- apply allowlist -----------------------------------------------------
    if args.allowlist:
        try:
            allow = load_allowlist(args.allowlist)
        except (OSError, ValueError) as exc:
            print(f"deadcode-py: failed to read allowlist: {exc}", file=sys.stderr)
            return 2
        dead = apply_allowlist(dead, allow)

    # --- filter by confidence -----------------------------------------------
    threshold = _CONFIDENCE_ORDER[args.min_confidence]
    dead = [d for d in dead if _CONFIDENCE_ORDER[d.confidence] >= threshold]

    # --- emit allowlist mode short-circuits ----------------------------------
    if args.allowlist_emit:
        sys.stdout.write(emit_allowlist(dead))
        if not sys.stdout.isatty():
            sys.stdout.write("\n")
        return 0

    # --- format --------------------------------------------------------------
    fmt = FORMATTERS[args.format]
    color = not args.no_color and sys.stdout.isatty()
    output = fmt(dead, color=color)
    if output:
        print(output)

    return 1 if dead else 0


if __name__ == "__main__":
    raise SystemExit(main())
