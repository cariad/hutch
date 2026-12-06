from hutch.hostnames import get_system_hostname
from hutch.models import PullZone


def test_get_system_hostname(pull_zone: PullZone) -> None:
    """Test that `get_system_hostname` gives the pull zone's `b-cdn.net` hostname."""

    hostname = get_system_hostname(pull_zone)

    assert hostname == "cariad-engineering-20261205123456.b-cdn.net"
