"""Fixture: decorators mark functions as used."""


class _Fake:
    def route(self, path):
        def wrap(fn):
            return fn
        return wrap


app = _Fake()


@app.route("/hello")
def hello():
    return "hi"


@app.route("/bye")
def bye():
    return "bye"


def _unused_private():
    return 0
