"""Module with live, referenced symbols."""

from sample_project.mixed import helper_used


def public_entry():
    """Imported by main.py elsewhere — counts as used."""
    return helper_used() + 1


def _private_used():
    return 42


_ = _private_used()
print(public_entry)
