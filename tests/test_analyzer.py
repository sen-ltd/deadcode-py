"""Tests for deadcode_py.analyzer."""

from deadcode_py.analyzer import analyze_source


def _names(symbols):
    return {(s.name, s.kind) for s in symbols}


def test_extracts_top_level_function():
    a = analyze_source("def foo():\n    return 1\n", "t.py")
    assert ("foo", "function") in _names(a.symbols)


def test_extracts_top_level_class():
    a = analyze_source("class Bar:\n    pass\n", "t.py")
    assert ("Bar", "class") in _names(a.symbols)


def test_extracts_methods_with_parent_class():
    src = "class C:\n    def m(self):\n        return 1\n"
    a = analyze_source(src, "t.py")
    methods = [s for s in a.symbols if s.kind == "method"]
    assert len(methods) == 1
    assert methods[0].name == "m"
    assert methods[0].parent == "C"


def test_extracts_module_level_var():
    a = analyze_source("X = 1\n_y = 2\n", "t.py")
    names = _names(a.symbols)
    assert ("X", "var") in names
    assert ("_y", "var") in names


def test_does_not_extract_nested_functions_as_top_level():
    src = "def outer():\n    def inner():\n        return 1\n    return inner\n"
    a = analyze_source(src, "t.py")
    assert ("outer", "function") in _names(a.symbols)
    assert ("inner", "function") not in _names(a.symbols)


def test_dunder_flag_set_on_init():
    src = "class C:\n    def __init__(self):\n        pass\n"
    a = analyze_source(src, "t.py")
    init = next(s for s in a.symbols if s.name == "__init__")
    assert init.is_dunder is True


def test_extracts_name_references_load_context():
    src = "def foo(): return 1\nx = foo()\n"
    a = analyze_source(src, "t.py")
    assert "foo" in a.references


def test_extracts_attribute_references():
    src = "obj.some_method()\n"
    a = analyze_source(src, "t.py")
    assert "some_method" in a.references


def test_extracts_import_from():
    src = "from mod import helper\n"
    a = analyze_source(src, "t.py")
    assert "helper" in a.imported_names
    assert "helper" in a.references


def test_extracts_import_with_alias():
    src = "from mod import helper as h\n"
    a = analyze_source(src, "t.py")
    assert "h" in a.imported_names
    assert "h" in a.references


def test_extracts_dunder_all_list():
    src = '__all__ = ["foo", "bar"]\ndef foo(): pass\ndef bar(): pass\ndef baz(): pass\n'
    a = analyze_source(src, "t.py")
    assert a.exported == {"foo", "bar"}


def test_extracts_dunder_all_tuple():
    src = '__all__ = ("foo",)\ndef foo(): pass\n'
    a = analyze_source(src, "t.py")
    assert a.exported == {"foo"}


def test_decorator_bare_name_extracted():
    src = "@cached\ndef f(): pass\n"
    a = analyze_source(src, "t.py")
    f = next(s for s in a.symbols if s.name == "f")
    assert "cached" in f.decorators


def test_decorator_dotted_name_extracted():
    src = "@app.route('/hi')\ndef hi(): pass\n"
    a = analyze_source(src, "t.py")
    hi = next(s for s in a.symbols if s.name == "hi")
    assert "app.route" in hi.decorators


def test_async_function_is_collected():
    src = "async def worker():\n    return 1\n"
    a = analyze_source(src, "t.py")
    assert ("worker", "function") in _names(a.symbols)
