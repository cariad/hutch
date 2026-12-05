from unittest.mock import patch

from friendrequest import FriendRequest
from pytest import mark

from hutch.bunny import Bunny
from hutch.models import PullZone
from hutch.models.pull_zone import PullZoneHostname
from tests.responses import expect_pull_zone_page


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
        "cariad.engineering",
        1,
        [
            {
                "Hostnames": [
                    {
                        "Id": 10,
                        "Value": "cariad.engineering",
                    },
                ],
                "Id": 1,
            },
        ],
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain(domain)

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=10,
                Value="cariad.engineering",
            ),
        ],
        Id=1,
    )

    assert zone == expected

    requests.assert_all_called()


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
        "cariad.engineering",
        1,
        [
            {
                "Hostnames": [
                    {
                        "Id": 10,
                        "Value": hostname,
                    },
                ],
                "Id": 1,
            },
        ],
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=10,
                Value=hostname,
            ),
        ],
        Id=1,
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_pull_zone_by_domain__exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` skips zones that only partly match."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Hostnames": [
                    {
                        "Id": 10,
                        "Value": "notcariad.engineering",
                    },
                ],
                "Id": 1,
            },
            {
                "Hostnames": [
                    {
                        "Id": 20,
                        "Value": "www.cariad.engineering",
                    },
                ],
                "Id": 2,
            },
            {
                "Hostnames": [
                    {
                        "Id": 30,
                        "Value": "cariad.engineering",
                    },
                ],
                "Id": 3,
            },
        ],
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=30,
                Value="cariad.engineering",
            ),
        ],
        Id=3,
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_pull_zone_by_domain__later_hostname(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` matches any of a zone's hostnames."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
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
            },
        ],
    )

    with patch("hutch.bunny.requests", requests):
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
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_pull_zone_by_domain__later_page(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` finds a pull zone on a later page."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Hostnames": [
                    {
                        "Id": 10,
                        "Value": "notcariad.engineering",
                    },
                ],
                "Id": 1,
            },
        ],
        has_more_items=True,
    )

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        2,
        [
            {
                "Hostnames": [
                    {
                        "Id": 20,
                        "Value": "cariad.engineering",
                    },
                ],
                "Id": 2,
            },
        ],
        has_more_items=True,
    )

    # No request for page 3 is expected, so the search must stop at the match.

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=20,
                Value="cariad.engineering",
            ),
        ],
        Id=2,
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_pull_zone_by_domain__no_exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` returns `None` for partial matches."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Hostnames": [
                    {
                        "Id": 10,
                        "Value": "notcariad.engineering",
                    },
                ],
                "Id": 1,
            },
        ],
        has_more_items=True,
    )

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        2,
        [
            {
                "Hostnames": [
                    {
                        "Id": 20,
                        "Value": "www.cariad.engineering",
                    },
                ],
                "Id": 2,
            },
        ],
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    assert zone is None

    requests.assert_all_called()


def test_get_pull_zone_by_domain__none(bunny: Bunny, requests: FriendRequest) -> None:
    """Test that `get_pull_zone_by_domain` returns `None` for no match."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        1,
        [],
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    assert zone is None

    requests.assert_all_called()


def test_get_pull_zone_by_domain__null_hostname(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` skips null hostnames."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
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
            },
            {
                "Hostnames": [
                    {
                        "Id": 20,
                        "Value": "cariad.engineering",
                    },
                ],
                "Id": 2,
            },
        ],
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=20,
                Value="cariad.engineering",
            ),
        ],
        Id=2,
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_pull_zone_by_domain__null_hostnames(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` skips zones with a null list of hostnames."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Hostnames": None,
                "Id": 1,
            },
            {
                "Hostnames": [
                    {
                        "Id": 20,
                        "Value": "cariad.engineering",
                    },
                ],
                "Id": 2,
            },
        ],
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    expected = PullZone(
        Hostnames=[
            PullZoneHostname(
                Id=20,
                Value="cariad.engineering",
            ),
        ],
        Id=2,
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_pull_zone_by_domain__null_items(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone_by_domain` returns `None` for a null list of zones."""

    expect_pull_zone_page(
        requests,
        "cariad.engineering",
        1,
        None,
    )

    with patch("hutch.bunny.requests", requests):
        zone = bunny.get_pull_zone_by_domain("cariad.engineering")

    assert zone is None

    requests.assert_all_called()
