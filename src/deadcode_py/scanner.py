"""Walk filesystem paths and yield (file_path, source_text) pairs.

We deliberately use stdlib `fnmatch` so `deadcode-py` has zero runtime deps.
"""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import Iterable, Iterator


DEFAULT_EXCLUDE = (
    "*/.venv/*",
    "*/venv/*",
    "*/.git/*",
    "*/__pycache__/*",
    "*/build/*",
    "*/dist/*",
    "*/.tox/*",
    "*/.mypy_cache/*",
    "*/.pytest_cache/*",
    "*/node_modules/*",
)


def iter_python_files(
    roots: Iterable[str | os.PathLike[str]],
    *,
    include: Iterable[str] = (),
    exclude: Iterable[str] = (),
) -> Iterator[Path]:
    """Recursively yield .py files under each root.

    - `include`: if non-empty, only yield files matching at least one glob.
    - `exclude`: files matching any of these globs are skipped. These are
      merged with a sensible default exclude list.
    """
    include_patterns = tuple(include)
    exclude_patterns = tuple(exclude) + DEFAULT_EXCLUDE

    for root in roots:
        path = Path(root)
        if path.is_file():
            if _matches(path, include_patterns, exclude_patterns):
                yield path
            continue
        if not path.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(path):
            # Prune obviously-bad directories early for speed on large trees.
            dirnames[:] = [d for d in dirnames if not _is_pruned_dir(d)]
            for fname in filenames:
                if not fname.endswith(".py"):
                    continue
                fp = Path(dirpath) / fname
                if _matches(fp, include_patterns, exclude_patterns):
                    yield fp


def read_sources(files: Iterable[Path]) -> Iterator[tuple[str, str]]:
    """Yield (file_path_str, source_text) for each file, skipping unreadable ones."""
    for fp in files:
        try:
            text = fp.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        yield str(fp), text


def _is_pruned_dir(name: str) -> bool:
    return name in {
        ".venv",
        "venv",
        ".git",
        "__pycache__",
        "build",
        "dist",
        ".tox",
        ".mypy_cache",
        ".pytest_cache",
        "node_modules",
    }


def _matches(path: Path, include: tuple[str, ...], exclude: tuple[str, ...]) -> bool:
    s = str(path)
    for pat in exclude:
        if fnmatch.fnmatch(s, pat):
            return False
    if not include:
        return True
    for pat in include:
        if fnmatch.fnmatch(s, pat) or fnmatch.fnmatch(path.name, pat):
            return True
    return False
