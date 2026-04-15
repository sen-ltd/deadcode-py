"""Fixture: __all__ should suppress public symbols from dead detection."""

__all__ = ["exported_public"]


def exported_public():
    return 1


def not_exported():
    return 2
