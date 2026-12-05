from typing import Any

from friendrequest import FriendRequest
from pytest import mark

from hutch.bunny import Bunny
from hutch.models import PullZone, PullZoneHostname
from tests.responses import expect_pull_zone_page, make_pull_zone


@mark.parametrize(
    "domain",
    [
        "cariad.engineering",
        "Cariad.Engineering",
        "cariad.engineering.",
    ],
)
def test_get_pull_zone_by_domain(
    bunny: Bunny,
    domain: str,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` gets a pull zone by domain."""

    # Every form of the domain is searched for in its normalised form.
    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="cariad.engineering",
                hostname_id=10,
                name="pull-zone-1",
                pull_zone_id=1,
            ),
        ],
        search="cariad.engineering",
    )

    zone = bunny.get_pull_zone_by_domain(domain)

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=10,
                Value="cariad.engineering",
            ),
        ],
        Id=1,
        Name="pull-zone-1",
    )

    assert zone == expected


@mark.parametrize(
    "hostname",
    [
        "Cariad.Engineering",
        "cariad.engineering.",
    ],
)
def test_get_pull_zone_by_domain__normalised_hostname(
    bunny: Bunny,
    hostname: str,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` matches hostnames in any form."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname=hostname,
                hostname_id=10,
                name="pull-zone-1",
                pull_zone_id=1,
            ),
        ],
    )

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=10,
                Value=hostname,
            ),
        ],
        Id=1,
        Name="pull-zone-1",
    )

    assert zone == expected


def test_get_pull_zone_by_domain__exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` skips zones that only partly match."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="notcariad.engineering",
                hostname_id=10,
                name="pull-zone-1",
                pull_zone_id=1,
            ),
            make_pull_zone(
                hostname="www.cariad.engineering",
                hostname_id=20,
                name="pull-zone-2",
                pull_zone_id=2,
            ),
            make_pull_zone(
                hostname="cariad.engineering",
                hostname_id=30,
                name="pull-zone-3",
                pull_zone_id=3,
            ),
        ],
    )

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=30,
                Value="cariad.engineering",
            ),
        ],
        Id=3,
        Name="pull-zone-3",
    )

    assert zone == expected


def test_get_pull_zone_by_domain__later_hostname(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` matches any of a zone's hostnames."""

    expect_pull_zone_page(
        requests,
        1,
        [
            {
                "Hostnames": [
                    {
                        "Id": 10,
                        "Value": "cariad.b-cdn.net",
                    },
                    {
                        "Id": 11,
                        "Value": "cariad.engineering",
                    },
                ],
                "Id": 1,
                "Name": "pull-zone-1",
            },
        ],
    )

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=10,
                Value="cariad.b-cdn.net",
            ),
            PullZoneHostname(
                Id=11,
                Value="cariad.engineering",
            ),
        ],
        Id=1,
        Name="pull-zone-1",
    )

    assert zone == expected


def test_get_pull_zone_by_domain__later_page(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` finds a pull zone on a later page."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="notcariad.engineering",
                hostname_id=10,
                name="pull-zone-1",
                pull_zone_id=1,
            ),
        ],
        has_more_items=True,
    )

    expect_pull_zone_page(
        requests,
        2,
        [
            make_pull_zone(
                hostname="cariad.engineering",
                hostname_id=20,
                name="pull-zone-2",
                pull_zone_id=2,
            ),
        ],
        has_more_items=True,
    )

    # No request for page 3 is expected, so the search must stop at the match.

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=20,
                Value="cariad.engineering",
            ),
        ],
        Id=2,
        Name="pull-zone-2",
    )

    assert zone == expected


def test_get_pull_zone_by_domain__no_exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` returns `None` for partial matches."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="notcariad.engineering",
                hostname_id=10,
                name="pull-zone-1",
                pull_zone_id=1,
            ),
        ],
        has_more_items=True,
    )

    expect_pull_zone_page(
        requests,
        2,
        [
            make_pull_zone(
                hostname="www.cariad.engineering",
                hostname_id=20,
                name="pull-zone-2",
                pull_zone_id=2,
            ),
        ],
    )

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    assert zone is None


@mark.parametrize(
    "items",
    [
        [],
        None,
    ],
)
def test_get_pull_zone_by_domain__no_items(
    bunny: Bunny,
    items: list[dict[str, Any]] | None,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` returns `None` for an empty or null list."""

    expect_pull_zone_page(
        requests,
        1,
        items,
    )

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    assert zone is None


def test_get_pull_zone_by_domain__null_hostname(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` skips null hostnames."""

    expect_pull_zone_page(
        requests,
        1,
        [
            {
                "Hostnames": [
                    {
                        "Id": 10,
                        "Value": None,
                    },
                ],
                "Id": 1,
                "Name": "pull-zone-1",
            },
            make_pull_zone(
                hostname="cariad.engineering",
                hostname_id=20,
                name="pull-zone-2",
                pull_zone_id=2,
            ),
        ],
    )

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=20,
                Value="cariad.engineering",
            ),
        ],
        Id=2,
        Name="pull-zone-2",
    )

    assert zone == expected


def test_get_pull_zone_by_domain__null_hostnames(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` skips zones with a null list of hostnames."""

    expect_pull_zone_page(
        requests,
        1,
        [
            {
                "Hostnames": None,
                "Id": 1,
                "Name": "pull-zone-1",
            },
            make_pull_zone(
                hostname="cariad.engineering",
                hostname_id=20,
                name="pull-zone-2",
                pull_zone_id=2,
            ),
        ],
    )

    zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=20,
                Value="cariad.engineering",
            ),
        ],
        Id=2,
        Name="pull-zone-2",
    )

    assert zone == expected
