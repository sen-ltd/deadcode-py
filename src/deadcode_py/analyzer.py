"""AST visitor for extracting definitions and references from a Python file.

The analyzer is a pure function over source strings. It does not touch the
filesystem, which makes it trivial to test by feeding in string fixtures.

Definitions collected:
  - Top-level functions
  - Top-level classes
  - Methods on classes
  - Module-level variable assignments

References collected:
  - `Name` nodes used in Load context
  - `Attribute` nodes (we record the attribute name)
  - `import ... from X import y` target names
  - Decorator expressions (both bare names and `app.route(...)` style)

Additionally we extract `__all__` contents when present as a literal list/tuple,
because names in `__all__` must never be reported as dead.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class Symbol:
    """A definition we may later flag as dead."""

    name: str
    kind: str  # "function" | "class" | "method" | "var"
    lineno: int
    file: str
    # For methods, the owning class name. For other kinds, "".
    parent: str = ""
    # Decorator names seen on the definition (bare names and dotted tails).
    decorators: tuple[str, ...] = ()
    # True if this is a dunder (e.g. __init__, __repr__). Dunders are never dead.
    is_dunder: bool = False


@dataclass
class FileAnalysis:
    """The full symbol graph for one file."""

    file: str
    symbols: list[Symbol] = field(default_factory=list)
    references: set[str] = field(default_factory=set)
    exported: set[str] = field(default_factory=set)  # from __all__
    # Imported names (`from x import foo`) — these are considered "references"
    # to `foo` if any module in the scanned set defines `foo`.
    imported_names: set[str] = field(default_factory=set)


def analyze_source(source: str, file: str = "<string>") -> FileAnalysis:
    """Parse `source` and return its symbol graph.

    Raises SyntaxError on invalid Python. Callers decide how to recover.
    """
    tree = ast.parse(source, filename=file)
    analysis = FileAnalysis(file=file)

    # First pass: definitions (top-level functions, classes, methods, vars)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            analysis.symbols.append(
                Symbol(
                    name=node.name,
                    kind="function",
                    lineno=node.lineno,
                    file=file,
                    decorators=_decorator_names(node.decorator_list),
                    is_dunder=_is_dunder(node.name),
                )
            )
        elif isinstance(node, ast.ClassDef):
            analysis.symbols.append(
                Symbol(
                    name=node.name,
                    kind="class",
                    lineno=node.lineno,
                    file=file,
                    decorators=_decorator_names(node.decorator_list),
                )
            )
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    analysis.symbols.append(
                        Symbol(
                            name=child.name,
                            kind="method",
                            lineno=child.lineno,
                            file=file,
                            parent=node.name,
                            decorators=_decorator_names(child.decorator_list),
                            is_dunder=_is_dunder(child.name),
                        )
                    )
        elif isinstance(node, ast.Assign):
            # Module-level `NAME = ...` assignments, except `__all__`.
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id != "__all__":
                    analysis.symbols.append(
                        Symbol(
                            name=target.id,
                            kind="var",
                            lineno=node.lineno,
                            file=file,
                            is_dunder=_is_dunder(target.id),
                        )
                    )
            # Extract __all__ contents if present.
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                if node.targets[0].id == "__all__":
                    analysis.exported |= _literal_strings(node.value)

    # Second pass: references (full-tree walk).
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            analysis.references.add(node.id)
        elif isinstance(node, ast.Attribute):
            analysis.references.add(node.attr)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                analysis.imported_names.add(alias.asname or alias.name)
                # Also register the bound local name as a "reference" so that
                # `from x import foo` counts as use-sites for `foo`.
                analysis.references.add(alias.asname or alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                analysis.references.add((alias.asname or alias.name).split(".")[0])

    return analysis


def analyze_many(sources: Iterable[tuple[str, str]]) -> list[FileAnalysis]:
    """Convenience: analyze multiple (file, source) pairs.

    Files with syntax errors are skipped (we cannot reason about them).
    """
    out: list[FileAnalysis] = []
    for file, src in sources:
        try:
            out.append(analyze_source(src, file))
        except SyntaxError:
            continue
    return out


def _decorator_names(decorators: list[ast.expr]) -> tuple[str, ...]:
    """Extract a flat name from each decorator expression.

    - `@foo`           → "foo"
    - `@foo.bar`       → "foo.bar"
    - `@app.route(...)`→ "app.route"
    - `@functools.wraps(x)` → "functools.wraps"
    """
    names: list[str] = []
    for dec in decorators:
        if isinstance(dec, ast.Call):
            target = dec.func
        else:
            target = dec
        names.append(_dotted_name(target))
    return tuple(names)


def _dotted_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dotted_name(node.value)}.{node.attr}"
    return ""


def _literal_strings(node: ast.expr | None) -> set[str]:
    """Extract string literals from a list/tuple/set literal, if possible."""
    out: set[str] = set()
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        for elt in node.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                out.add(elt.value)
    return out


def _is_dunder(name: str) -> bool:
    return name.startswith("__") and name.endswith("__") and len(name) > 4
