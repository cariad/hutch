from enum import IntEnum


class ReturnCode(IntEnum):
    """CLI return code."""

    SUCCESS = 0
    """The invocation was successful."""

    UNHANDLED_ERROR = 3
    """The invocation failed due to an unhandled error."""

    NO_API_KEY = 4
    """The invocation failed because an API key wasn't found."""

    INVALID_CONFIGURATION = 5
    """The invocation failed because the configuration file couldn't be used."""

    TOO_MANY_EDGE_RULES = 6
    """The invocation failed because the configuration needs too many edge rules."""

    NO_DNS_ZONE = 7
    """The invocation failed because the domain isn't in a bunny.net DNS zone."""

    NO_DNS_ZONE_NAMESERVERS = 8
    """The invocation failed because bunny.net didn't give the DNS zone's nameservers."""

    NAMESERVER_LOOKUP_FAILED = 9
    """The invocation failed because the domain's nameservers couldn't be looked up."""

    NAMESERVERS_NOT_SET = 10
    """The invocation failed because the domain doesn't use bunny.net's nameservers."""

    DOMAINS_IN_DIFFERENT_PULL_ZONES = 11
    """The invocation failed because the website's domains are in different pull zones."""

    NOT_CONFIRMED = 12
    """The invocation changed nothing because the user didn't confirm the changes."""

    FILES_NOT_IMMUTABLE = 13
    """The invocation failed because files would be cached for five minutes, not a year."""
