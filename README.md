# deadcode-py

> AST-based dead-code detector for Python with **confidence tiers**, **first-class allowlists**, and **CI-friendly output**.

Python's dynamism makes fully-accurate dead-code detection impossible: `getattr`, duck-typed method calls, plugin imports, and reflection all break static analysis. But most real legacy codebases still carry functions nobody has called in years. `deadcode-py` finds them with honest confidence labeling instead of pretending.

![screenshot](assets/screenshot.png)

## Why another one?

`vulture` is the incumbent and it's good. `deadcode-py` differs in three places:

1. **Explicit confidence tiers** (`high`, `medium`, `low`). Every finding is labeled so you know what's safe to delete vs. what needs a human. `high` = private function in a file that never references it, not in `__all__`, not decorated, not a test. `medium` = public function, unreferenced in the scanned set (could still be imported externally). `low` = methods, because `obj.foo()` is statically undecidable.
2. **First-class allowlist**: `deadcode.toml` with optional `reason` per entry. Run `--allowlist-emit` once on a legacy codebase to bootstrap it, tighten later.
3. **CI-friendly defaults**: `--min-confidence high` by default so your first CI integration doesn't explode with false positives. `--format github` emits workflow annotations.

Zero runtime dependencies. Stdlib `ast` + `tomllib` only.

## Install

```bash
pip install deadcode-py
# or run via docker (see below)
```

## Usage

```bash
# Default: only high-confidence findings. Safe to fail CI on.
deadcode-py src/

# Loosen to see everything (including undecidable method hints).
deadcode-py --min-confidence low src/

# JSON output for tooling.
deadcode-py --format json src/

# GitHub Actions annotations.
deadcode-py --format github src/

# Bootstrap an allowlist on a legacy codebase.
deadcode-py --allowlist-emit src/ > deadcode.toml

# Respect the allowlist in subsequent runs.
deadcode-py --allowlist deadcode.toml src/
```

## Heuristics

`deadcode-py` suppresses findings when the symbol is:

- In the module's `__all__`
- Named `test_*` in a file named `test_*.py` or `*_test.py` (pytest discovery)
- A dunder method (`__init__`, `__repr__`, ...)
- Decorated with a known "used" decorator — Flask/FastAPI routes, Django signal receivers, pytest fixtures, Celery tasks, click commands. Extend with `--used-decorator NAME`.

## Exit codes

| Code | Meaning |
|------|---------|
| 0    | No dead code at `--min-confidence` |
| 1    | Dead code found |
| 2    | Config error (bad allowlist, etc) |

## Docker

```bash
docker build -t deadcode-py .
docker run --rm -v "$PWD":/work deadcode-py src/
docker run --rm -v "$PWD":/work deadcode-py --format json src/
```

## The honest limitations

Static analysis in Python is fundamentally incomplete. `deadcode-py` will **miss** dead code when:

- A function is called by name via `getattr(module, "func_name")` — e.g. plugin systems, dynamic dispatch tables, handler registries keyed by string.
- A framework imports by string reference (Django `INSTALLED_APPS`, Celery task names).
- A class method is reached through a metaclass or decorator-built registry.

It will produce **false positives** when:

- A public symbol is used by an external consumer you don't control (hence `medium` confidence, not `high`, for public functions).
- A method is only called via duck typing on a protocol (hence `low` confidence for all methods).

The confidence tiers are a UX concession to this undecidability. Use `high` findings as hard CI gates, `medium` as a review queue, and `low` as a periodic cleanup hint.

## License

MIT

<!-- sen-publish:links -->
## Links

- 📝 dev.to: https://dev.to/sendotltd/dead-code-in-python-is-undecidable-so-i-built-a-detector-that-admits-it-1k8j
<!-- /sen-publish:links -->
