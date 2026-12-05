from io import BytesIO
from typing import Any

from friendrequest import FriendRequest
from friendrequest.expectations import CallExpectations
from requests import Response


def expect_add_storage_zone(
    requests: FriendRequest,
    name: str,
) -> CallExpectations:
    """
    Expect a request to add a storage zone.

    Args:
        requests: `FriendRequest` to set the expectation on.
        name: Expected storage zone name.

    Returns:
        The call's expectations, to describe the response with.
    """

    return requests.expect.post(
        "/storagezone",
        json={
            "Name": name,
            "Region": "DE",
            "ReplicationRegions": [
                "BR",
                "CZ",
                "ES",
                "HK",
                "JH",
                "JP",
                "LA",
                "MI",
                "NY",
                "SE",
                "SG",
                "SYD",
                "UK",
                "WA",
            ],
            "StorageZoneType": 0,
            "ZoneTier": 1,
        },
    )


def expect_pull_zone_page(
    requests: FriendRequest,
    search: str,
    page: int,
    items: list[dict[str, Any]] | None,
    has_more_items: bool = False,
) -> None:
    """
    Expect a request for a page of pull zones.

    Args:
        requests: `FriendRequest` to set the expectation on.
        search: Expected search term.
        page: Expected page number.
        items: Pull zones to respond with.
        has_more_items: Whether to respond that more pages follow.
    """

    requests.expect.get(
        "/pullzone",
        params={
            "page": str(page),
            "search": search,
        },
    ).with_response(
        json={
            "CurrentPage": page,
            "HasMoreItems": has_more_items,
            "Items": items,
        },
    )


def make_response(
    status: int,
    body: str = "",
) -> Response:
    """
    Make a response.

    Args:
        status: HTTP status code.
        body: Body.

    Returns:
        Response.
    """

    response = Response()

    response.raw = BytesIO(body.encode())
    response.status_code = status
    response.url = "https://api.bunny.net/foo"

    return response
