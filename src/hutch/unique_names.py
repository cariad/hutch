from collections.abc import Iterable
from datetime import datetime
from re import escape, fullmatch

from hutch.domains import normalize_domain


def _get_stem(domain: str) -> str:
    """
    Get the part of a unique name that comes from a domain.

    No two domains give the same stem. A dot can't simply be removed, because
    `mysite.com` and `my.site.com` would then share one, and can't simply become a
    hyphen, because `my-site.com` and `my.site.com` would.

    Args:
        domain: Domain.

    Returns:
        The normalised domain, with each of its hyphens doubled, then each of its
        dots replaced by a hyphen.
    """

    return normalize_domain(domain).replace("-", "--").replace(".", "-")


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
        The domain with hyphens for its dots, then a hyphen, then a 14-digit
        timestamp. A hyphen in the domain itself is doubled, so that no two
        domains give the same name.
    """

    return f"{_get_stem(domain)}-{now:%Y%m%d%H%M%S}"
