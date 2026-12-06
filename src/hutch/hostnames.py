from hutch.domains import normalize_domain
from hutch.models import PullZone, PullZoneHostname


def find_hostname(pull_zone: PullZone, hostname: str) -> PullZoneHostname | None:
    """
    Find a hostname among a pull zone's hostnames.

    Args:
        pull_zone: Pull zone.
        hostname: Hostname to find, in any letter case.

    Returns:
        The pull zone's hostname if it has it, otherwise `None`.
    """

    hostname = normalize_domain(hostname)

    for candidate in pull_zone.Hostnames or []:
        if candidate.Value and normalize_domain(candidate.Value) == hostname:
            return candidate

    return None


def get_system_hostname(pull_zone: PullZone) -> str:
    """
    Get the hostname that bunny.net gives a pull zone.

    Args:
        pull_zone: Pull zone.

    Returns:
        The pull zone's `b-cdn.net` hostname.
    """

    return f"{pull_zone.Name}.b-cdn.net"


def has_custom_hostname(pull_zone: PullZone) -> bool:
    """
    Check whether a pull zone has any hostname that bunny.net didn't make.

    Args:
        pull_zone: Pull zone.

    Returns:
        `True` if the pull zone has a custom hostname.
    """

    return any(not hostname.IsSystemHostname for hostname in pull_zone.Hostnames or [])
