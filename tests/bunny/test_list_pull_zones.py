from typing import Any
from unittest.mock import Mock

from friendrequest import FriendRequest
from pytest import mark, param

from hutch.bunny import Bunny
from hutch.models import PullZone
from tests.responses import expect_pull_zone_page, make_pull_zone


def test_list_pull_zones(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `list_pull_zones` lists every pull zone."""

    first = make_pull_zone(
        hostname="cariad.engineering",
        hostname_id=10,
        name="pull-zone-1",
        pull_zone_id=1,
    )

    second = make_pull_zone(
        hostname="notcariad.engineering",
        hostname_id=20,
        name="pull-zone-2",
        pull_zone_id=2,
    )

    expect_pull_zone_page(
        requests,
        1,
        [
            first,
            second,
        ],
        search=None,
    )

    pull_zones = bunny.list_pull_zones()

    expected = [
        PullZone.model_validate(first),
        PullZone.model_validate(second),
    ]

    assert pull_zones == expected


@mark.parametrize(
    "items",
    [
        param([], id="empty"),
        param(None, id="null"),
    ],
)
def test_list_pull_zones__no_items(
    bunny: Bunny,
    items: list[dict[str, Any]] | None,
    requests: FriendRequest,
) -> None:
    """Test that `list_pull_zones` lists nothing from an empty or null list."""

    expect_pull_zone_page(
        requests,
        1,
        items,
        search=None,
    )

    pull_zones = bunny.list_pull_zones()

    assert pull_zones == []


def test_list_pull_zones__no_search(
    bunny: Bunny,
    mock_request: Mock,
) -> None:
    """Test that `list_pull_zones` asks for a page without a search term."""

    mock_request.return_value.json.return_value = {
        "CurrentPage": 1,
        "HasMoreItems": False,
        "Items": [],
    }

    bunny.list_pull_zones()

    expected = {
        "page": "1",
    }

    assert mock_request.call_args.kwargs["params"] == expected


def test_list_pull_zones__null_items_before_last_page(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `list_pull_zones` reads the pages after a null list."""

    only = make_pull_zone(
        hostname="cariad.engineering",
        hostname_id=10,
        name="pull-zone-1",
        pull_zone_id=1,
    )

    expect_pull_zone_page(
        requests,
        1,
        None,
        has_more_items=True,
        search=None,
    )

    expect_pull_zone_page(
        requests,
        2,
        [
            only,
        ],
        search=None,
    )

    pull_zones = bunny.list_pull_zones()

    expected = [
        PullZone.model_validate(only),
    ]

    assert pull_zones == expected


def test_list_pull_zones__several_pages(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `list_pull_zones` lists the pull zones of every page, in order."""

    first = make_pull_zone(
        hostname="cariad.engineering",
        hostname_id=10,
        name="pull-zone-1",
        pull_zone_id=1,
    )

    second = make_pull_zone(
        hostname="notcariad.engineering",
        hostname_id=20,
        name="pull-zone-2",
        pull_zone_id=2,
    )

    third = make_pull_zone(
        hostname="www.cariad.engineering",
        hostname_id=30,
        name="pull-zone-3",
        pull_zone_id=3,
    )

    expect_pull_zone_page(
        requests,
        1,
        [
            first,
        ],
        has_more_items=True,
        search=None,
    )

    expect_pull_zone_page(
        requests,
        2,
        [
            second,
        ],
        has_more_items=True,
        search=None,
    )

    expect_pull_zone_page(
        requests,
        3,
        [
            third,
        ],
        search=None,
    )

    # No request for page 4 is expected, so the listing must stop at the last page.

    pull_zones = bunny.list_pull_zones()

    expected = [
        PullZone.model_validate(first),
        PullZone.model_validate(second),
        PullZone.model_validate(third),
    ]

    assert pull_zones == expected


def test_list_pull_zones__timeout(
    bunny: Bunny,
    mock_request: Mock,
) -> None:
    """Test that `list_pull_zones` waits 30 seconds for a response."""

    mock_request.return_value.json.return_value = {
        "CurrentPage": 1,
        "HasMoreItems": False,
        "Items": [],
    }

    bunny.list_pull_zones()

    assert mock_request.call_args.kwargs["timeout"] == 30
