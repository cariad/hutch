from enum import StrEnum


class ProblemSlug(StrEnum):
    """Slug of a problem's documentation page."""

    NO_DNS_ZONE = "no-dns-zone"
    """The domain isn't in a bunny.net DNS zone."""
