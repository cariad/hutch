def normalize_domain(domain: str) -> str:
    """
    Get a key for comparing domain names.

    Two names that differ only by letter case or trailing dots give equal keys.

    Args:
        domain: Domain name.

    Returns:
        Comparison key.
    """

    return domain.rstrip(".").lower()


def sort_domains(*domains: str | None) -> tuple[str, ...]:
    """
    Normalise, deduplicate and sort domain names, so that equal sets compare equal.

    Args:
        domains: Domain names. Empty names and `None` are dropped.

    Returns:
        Unique normalised domain names in alphabetical order.
    """

    return tuple(sorted({normalize_domain(domain) for domain in domains if domain}))
