from collections.abc import Iterable
from datetime import datetime
from hashlib import sha256
from re import escape, fullmatch

from hutch.domains import normalize_domain

_HASH_LENGTH = 8
"""Number of hexadecimal digits of a domain's hash that a shortened stem ends with."""

_MAX_STEM_LENGTH = 48
"""
Longest stem that still fits in a pull zone's system hostname.

The whole name is one DNS label of the `b-cdn.net` hostname, which can be 63
characters at most. A hyphen and a 14-digit timestamp take 15 of those.
"""


def _get_stem(domain: str) -> str:
    """
    Get the part of a unique name that comes from a domain.

    No two domains give the same stem, short of a hash collision. A dot can't simply
    be removed, because `mysite.com` and `my.site.com` would then share one, and
    can't simply become a hyphen, because `my-site.com` and `my.site.com` would.

    Only shortened stems are 48 characters long, so a shortened stem can't equal an
    unshortened one, even if the unshortened stem happens to end in a hash.

    Args:
        domain: Domain.

    Returns:
        The normalised domain, with each of its hyphens doubled, then each of its
        dots replaced by a hyphen. A stem of 48 characters or more is cut short,
        then given a hyphen and the start of the domain's SHA-256 hash, so that it's
        48 characters exactly.
    """

    domain = normalize_domain(domain)
    stem = domain.replace("-", "--").replace(".", "-")

    if len(stem) < _MAX_STEM_LENGTH:
        return stem

    digest = sha256(domain.encode()).hexdigest()[:_HASH_LENGTH]
    return f"{stem[: _MAX_STEM_LENGTH - _HASH_LENGTH - 1]}-{digest}"


def is_unique_name(name: str | None, domains: Iterable[str]) -> bool:
    """
    Check whether a name is one that `make_unique_name` makes for any of some domains.

    Args:
        name: Name to check.
        domains: Domains.

    Returns:
        `True` if the name is what `make_unique_name` makes for one of the domains
        at some time.
    """

    if name is None:
        return False

    return any(
        fullmatch(rf"{escape(_get_stem(domain))}-\d{{14}}", name) for domain in domains
    )


def make_unique_name(domain: str, now: datetime) -> str:
    """
    Make a name for a domain's storage zone or pull zone that's unlikely to be taken.

    bunny.net shares these names between every account, so a name that's only the
    domain could already be someone else's.

    Args:
        domain: Domain.
        now: The current time, which makes the name unique.

    Returns:
        The domain in a temporally unique form.
    """

    return f"{_get_stem(domain)}-{now:%Y%m%d%H%M%S}"
