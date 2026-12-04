"""Collects new anime episode releases and publishes them as plain, validated data.

Everything read from the web is treated as hostile text: it is never executed, and
anything unexpected stops the build by raising ``Blocked``.
"""


class Blocked(Exception):
    """Unexpected content: the build must stop.

    Messages are always written by us. They never contain text from the web, which
    could otherwise inject commands into the GitHub Actions log.
    """
