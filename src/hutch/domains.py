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
