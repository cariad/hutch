from enum import IntEnum


class ReturnCode(IntEnum):
    """CLI return code."""

    SUCCESS = 0
    """The invocation was successful."""

    NO_API_KEY = 3
    """The invocation failed because an API key wasn't found."""

    NO_DNS_ZONE = 4
    """The invocation failed because the domain isn't managed by bunny.net."""
