"""Tests for deadcode_py.classifier."""

from deadcode_py.analyzer import analyze_source
from deadcode_py.classifier import classify


def _by_name(dead, name):
    return next((d for d in dead if d.name == name), None)


def test_private_unreferenced_function_is_high():
    a = analyze_source("def _helper():\n    return 1\n", "mod.py")
    dead = classify([a])
    d = _by_name(dead, "_helper")
    assert d is not None and d.confidence == "high"


def test_public_unreferenced_function_is_medium():
    a = analyze_source("def helper():\n    return 1\n", "mod.py")
    dead = classify([a])
    d = _by_name(dead, "helper")
    assert d is not None and d.confidence == "medium"


def test_referenced_function_is_not_dead():
    a = analyze_source("def helper(): return 1\nprint(helper())\n", "mod.py")
    dead = classify([a])
    assert _by_name(dead, "helper") is None


def test_method_flagged_as_low_confidence():
    src = "class C:\n    def orphan(self):\n        return 1\n"
    a = analyze_source(src, "mod.py")
    dead = classify([a])
    d = _by_name(dead, "orphan")
    assert d is not None and d.confidence == "low"


def test_dunder_method_never_reported():
    src = "class C:\n    def __init__(self): pass\n    def __repr__(self): return ''\n"
    a = analyze_source(src, "mod.py")
    dead = classify([a])
    assert _by_name(dead, "__init__") is None
    assert _by_name(dead, "__repr__") is None


def test_dunder_all_suppresses_public_symbol():
    src = '__all__ = ["api"]\ndef api(): return 1\ndef _priv(): return 2\n'
    a = analyze_source(src, "mod.py")
    dead = classify([a])
    assert _by_name(dead, "api") is None
    # _priv is still dead (private and unreferenced)
    assert _by_name(dead, "_priv") is not None


def test_test_function_in_test_file_suppressed():
    a = analyze_source("def test_thing():\n    assert True\n", "tests/test_things.py")
    dead = classify([a])
    assert _by_name(dead, "test_thing") is None


def test_test_function_in_non_test_file_not_suppressed():
    # A `test_something` function inside src/foo.py is not a pytest test.
    a = analyze_source("def test_thing():\n    return 1\n", "src/foo.py")
    dead = classify([a])
    assert _by_name(dead, "test_thing") is not None


def test_decorator_marks_function_as_used():
    src = "@app.route('/hi')\ndef hello(): return 'hi'\n"
    a = analyze_source(src, "mod.py")
    dead = classify([a])
    assert _by_name(dead, "hello") is None


def test_custom_used_decorator():
    src = "@my_task\ndef worker(): return 1\n"
    a = analyze_source(src, "mod.py")
    dead = classify([a], used_decorators=frozenset({"my_task"}))
    assert _by_name(dead, "worker") is None


def test_cross_module_reference_via_import():
    a1 = analyze_source("def shared():\n    return 1\n", "a.py")
    a2 = analyze_source("from a import shared\nprint(shared())\n", "b.py")
    dead = classify([a1, a2])
    assert _by_name(dead, "shared") is None


def test_private_module_var_is_low_confidence_dead():
    a = analyze_source("_UNUSED = 99\n", "mod.py")
    dead = classify([a])
    d = _by_name(dead, "_UNUSED")
    assert d is not None and d.confidence == "low"


def test_public_module_var_not_reported():
    a = analyze_source("PUBLIC = 1\n", "mod.py")
    dead = classify([a])
    assert _by_name(dead, "PUBLIC") is None


def test_private_class_is_high_confidence_dead():
    a = analyze_source("class _Internal:\n    pass\n", "mod.py")
    dead = classify([a])
    d = _by_name(dead, "_Internal")
    assert d is not None and d.confidence == "high"


def test_ordering_is_stable_by_file_then_line():
    src = "def _a(): pass\ndef _b(): pass\ndef _c(): pass\n"
    a = analyze_source(src, "mod.py")
    dead = classify([a])
    assert [d.name for d in dead] == ["_a", "_b", "_c"]
