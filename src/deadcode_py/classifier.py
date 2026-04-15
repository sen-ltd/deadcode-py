"""Classify symbols as dead with a confidence tier.

Input: a list of `FileAnalysis` for the whole scanned set.
Output: a list of `DeadSymbol` with confidence in {"high","medium","low"}.

The classifier is a pure function — no IO. Tests feed it in-memory graphs.

Confidence tiers
----------------
- **high**: module-private function (name starts with `_`) whose name is
  never referenced anywhere in the scanned set, is not in the owning module's
  `__all__`, is not a dunder, does not carry a framework decorator, and is not
  a pytest test function. This is the tier safe to fail CI on.
- **medium**: public function with no references anywhere in the scanned set.
  May still be used externally (e.g. library consumers), so don't auto-break
  CI on this tier in a library — but it's actionable for applications.
- **low**: methods on classes. Python's duck typing makes `obj.foo()`
  resolvable to any class statically, so we can't tell whether a method
  is reachable without whole-program type inference. Treat as a hint only.

Module-level variables: only reported at low confidence, and only if private
(leading underscore). Public module vars can be imported externally.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from deadcode_py.analyzer import FileAnalysis, Symbol


# Default set of decorators that mark a function as "used" even if no
# explicit call site exists. Routes are the classic case.
DEFAULT_USED_DECORATORS: frozenset[str] = frozenset(
    {
        # Flask
        "app.route",
        "bp.route",
        "blueprint.route",
        # FastAPI
        "app.get",
        "app.post",
        "app.put",
        "app.delete",
        "app.patch",
        "router.get",
        "router.post",
        "router.put",
        "router.delete",
        "router.patch",
        # Django
        "receiver",
        "register.filter",
        "register.simple_tag",
        "register.tag",
        # pytest
        "pytest.fixture",
        "fixture",
        # click
        "cli.command",
        "click.command",
        # celery
        "app.task",
        "celery.task",
    }
)


@dataclass(frozen=True)
class DeadSymbol:
    name: str
    kind: str
    file: str
    lineno: int
    confidence: str  # "high" | "medium" | "low"
    parent: str = ""

    @property
    def display(self) -> str:
        if self.parent:
            return f"{self.parent}.{self.name}"
        return self.name


def classify(
    analyses: Iterable[FileAnalysis],
    *,
    used_decorators: frozenset[str] = DEFAULT_USED_DECORATORS,
) -> list[DeadSymbol]:
    """Return the list of dead symbols ordered (file, lineno)."""
    analyses = list(analyses)

    # Union of all references across the scanned set.
    # Any name that appears as a reference anywhere is considered "reachable".
    global_refs: set[str] = set()
    exported_by_file: dict[str, set[str]] = {}
    for a in analyses:
        global_refs |= a.references
        exported_by_file[a.file] = a.exported

    dead: list[DeadSymbol] = []
    for a in analyses:
        for sym in a.symbols:
            conf = _classify_symbol(sym, a, global_refs, exported_by_file[a.file], used_decorators)
            if conf is not None:
                dead.append(
                    DeadSymbol(
                        name=sym.name,
                        kind=sym.kind,
                        file=sym.file,
                        lineno=sym.lineno,
                        confidence=conf,
                        parent=sym.parent,
                    )
                )

    dead.sort(key=lambda d: (d.file, d.lineno, d.name))
    return dead


def _classify_symbol(
    sym: Symbol,
    analysis: FileAnalysis,
    global_refs: set[str],
    exported: set[str],
    used_decorators: frozenset[str],
) -> str | None:
    """Return a confidence tier or None if the symbol is not dead."""

    # Dunders (e.g. __init__, __repr__) are implicit protocol methods.
    if sym.is_dunder:
        return None

    # Names listed in __all__ are part of the public API surface.
    if sym.name in exported:
        return None

    # Symbol is referenced anywhere.
    if sym.name in global_refs:
        return None

    # Pytest test functions — pytest discovers them by name convention.
    if _is_pytest_test(sym, analysis):
        return None

    # Decorator-marked (route handlers, fixtures, celery tasks, ...).
    for dec in sym.decorators:
        if dec in used_decorators:
            return None

    # Now classify by kind + visibility.
    is_private = sym.name.startswith("_")

    if sym.kind == "function":
        if is_private:
            return "high"
        return "medium"

    if sym.kind == "method":
        # Methods are fundamentally undecidable statically. Only flag at "low".
        # We skip public methods entirely to avoid noise; private methods on a
        # class where no `self._foo` use-site exists are also flagged low —
        # they're suggestive but not safe to auto-delete.
        return "low"

    if sym.kind == "class":
        if is_private:
            return "high"
        return "medium"

    if sym.kind == "var":
        # Module-level vars: only report private ones, at low confidence.
        if is_private:
            return "low"
        return None

    return None


def _is_pytest_test(sym: Symbol, analysis: FileAnalysis) -> bool:
    """pytest discovers functions named `test_*` in files named `test_*.py`
    or `*_test.py`. We respect that convention even without configuration.
    """
    if sym.kind != "function":
        return False
    if not sym.name.startswith("test_"):
        return False
    basename = analysis.file.replace("\\", "/").rsplit("/", 1)[-1]
    return basename.startswith("test_") or basename.endswith("_test.py")
