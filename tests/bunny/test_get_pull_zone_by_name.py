from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.models import PullZone, PullZoneHostname
from tests.responses import expect_pull_zone_page, make_pull_zone


def test_get_pull_zone_by_name(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_name` gets a pull zone by name."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="cariadengineering.b-cdn.net",
                hostname_id=10,
                name="cariadengineering",
                pull_zone_id=1,
            ),
        ],
        search="cariadengineering",
    )

    zone = bunny.get_pull_zone_by_name("cariadengineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=10,
                Value="cariadengineering.b-cdn.net",
            ),
        ],
        Id=1,
        Name="cariadengineering",
    )

    assert zone == expected


def test_get_pull_zone_by_name__exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_name` skips zones whose names only partly match."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="notcariadengineering.b-cdn.net",
                hostname_id=10,
                name="notcariadengineering",
                pull_zone_id=1,
            ),
            make_pull_zone(
                hostname="cariadengineering2.b-cdn.net",
                hostname_id=20,
                name="cariadengineering2",
                pull_zone_id=2,
            ),
            make_pull_zone(
                hostname="cariadengineering.b-cdn.net",
                hostname_id=30,
                name="cariadengineering",
                pull_zone_id=3,
            ),
        ],
        search="cariadengineering",
    )

    zone = bunny.get_pull_zone_by_name("cariadengineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=30,
                Value="cariadengineering.b-cdn.net",
            ),
        ],
        Id=3,
        Name="cariadengineering",
    )

    assert zone == expected


def test_get_pull_zone_by_name__later_page(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_name` finds a pull zone on a later page."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="notcariadengineering.b-cdn.net",
                hostname_id=10,
                name="notcariadengineering",
                pull_zone_id=1,
            ),
        ],
        has_more_items=True,
        search="cariadengineering",
    )

    expect_pull_zone_page(
        requests,
        2,
        [
            make_pull_zone(
                hostname="cariadengineering.b-cdn.net",
                hostname_id=20,
                name="cariadengineering",
                pull_zone_id=2,
            ),
        ],
        has_more_items=True,
        search="cariadengineering",
    )

    # No request for page 3 is expected, so the search must stop at the match.

    zone = bunny.get_pull_zone_by_name("cariadengineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=20,
                Value="cariadengineering.b-cdn.net",
            ),
        ],
        Id=2,
        Name="cariadengineering",
    )

    assert zone == expected


def test_get_pull_zone_by_name__no_exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_name` returns `None` for partial matches."""

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="notcariadengineering.b-cdn.net",
                hostname_id=10,
                name="notcariadengineering",
                pull_zone_id=1,
            ),
        ],
        search="cariadengineering",
    )

    zone = bunny.get_pull_zone_by_name("cariadengineering")

    assert zone is None
