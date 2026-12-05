from enum import IntEnum


class ReturnCode(IntEnum):
    """CLI return code."""

    SUCCESS = 0
    """The invocation was successful."""

    UNHANDLED_ERROR = 3
    """The invocation failed due to an unhandled error."""

    NO_API_KEY = 4
    """The invocation failed because an API key wasn't found."""

    NO_DNS_ZONE = 5
    """The invocation failed because the domain isn't managed by bunny.net."""

    NAMESERVER_LOOKUP_FAILED = 6
    """The invocation failed because the domain's nameservers couldn't be looked up."""

    NAMESERVERS_NOT_SET = 7
    """The invocation failed because the domain doesn't use bunny.net's nameservers."""
