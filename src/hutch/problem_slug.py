from enum import StrEnum


class ProblemSlug(StrEnum):
    """Slug of a problem's documentation page."""

    DOMAINS_IN_DIFFERENT_PULL_ZONES = "domains-in-different-pull-zones"
    """The website's two domains are hostnames of different pull zones."""

    FILES_NOT_IMMUTABLE = "files-not-immutable"
    """Files have extensions that Hutch doesn't cache for a year, and aren't ignored."""

    INVALID_CONFIGURATION = "invalid-configuration"
    """The configuration file couldn't be read, or doesn't describe a configuration."""

    NAMESERVER_LOOKUP_FAILED = "nameserver-lookup-failed"
    """The domain's nameservers couldn't be looked up in DNS."""

    NAMESERVERS_NOT_SET = "nameservers-not-set"
    """The domain doesn't use its bunny.net DNS zone's nameservers."""

    NO_DNS_ZONE = "no-dns-zone"
    """The domain isn't in a bunny.net DNS zone."""

    NO_DNS_ZONE_NAMESERVERS = "no-dns-zone-nameservers"
    """bunny.net didn't give the nameservers of the domain's DNS zone."""

    TOO_MANY_EDGE_RULES = "too-many-edge-rules"
    """The configuration needs more edge rules than a pull zone is allowed."""
