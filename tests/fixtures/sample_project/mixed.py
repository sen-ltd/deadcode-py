"""Module with both used and unused helpers plus a class."""


def helper_used():
    return 1


def _helper_dead():
    """High-confidence dead: private, unused."""
    return 2


class UserRequest:
    def __init__(self, data):
        self.data = data

    def format_v1(self):
        return self.data

    def format_v2(self):
        """Low-confidence dead: method, unreferenced anywhere."""
        return str(self.data)
