"""Module with obvious dead code — for end-to-end fixture tests."""


def _build_old_payload():
    """High-confidence dead: private, unreferenced."""
    return {"version": 1}


def _parse_v1_header(raw):
    """High-confidence dead: private, unreferenced."""
    return raw.split(":")


def migrate_schema():
    """Medium-confidence dead: public, unreferenced in this scanned set."""
    return True
