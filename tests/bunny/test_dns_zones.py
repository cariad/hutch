from typing import Any
from unittest.mock import patch

from friendrequest import FriendRequest
from pytest import mark

from hutch.bunny import get_dns_zone_by_domain
from hutch.client import Client
from hutch.models import DnsZone


def expect_page(
    requests: FriendRequest,
    search: str,
    page: int,
    items: list[dict[str, Any]] | None,
    has_more_items: bool = False,
) -> None:
    """
    Expect a request for a page of DNS zones.

    Args:
        requests: `FriendRequest` to set the expectation on.
        search: Expected search term.
        page: Expected page number.
        items: DNS zones to respond with.
        has_more_items: Whether to respond that more pages follow.
    """

    requests.expect.get(
        "/dnszone",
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


@mark.parametrize(
    "domain",
    [
        "cariad.engineering",
        "Cariad.Engineering",
        "cariad.engineering.",
    ],
)
def test_get_dns_zone_by_domain(
    client: Client,
    domain: str,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` gets a DNS zone by domain."""

    # Every form of the domain is searched for in its normalised form.
    expect_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Domain": "cariad.engineering",
                "Id": 1,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
        ],
    )

    with patch("hutch.client.requests", requests):
        zone = get_dns_zone_by_domain(client, domain)

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_dns_zone_by_domain__exact_match(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` skips zones that only partly match."""

    expect_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Domain": "notcariad.engineering",
                "Id": 1,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
            {
                "Domain": "www.cariad.engineering",
                "Id": 2,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
            {
                "Domain": "cariad.engineering",
                "Id": 3,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
        ],
    )

    with patch("hutch.client.requests", requests):
        zone = get_dns_zone_by_domain(client, "cariad.engineering")

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=3,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_dns_zone_by_domain__later_page(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` finds a DNS zone on a later page."""

    expect_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Domain": "notcariad.engineering",
                "Id": 1,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
        ],
        has_more_items=True,
    )

    expect_page(
        requests,
        "cariad.engineering",
        2,
        [
            {
                "Domain": "cariad.engineering",
                "Id": 2,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
        ],
        has_more_items=True,
    )

    # No request for page 3 is expected, so the search must stop at the match.

    with patch("hutch.client.requests", requests):
        zone = get_dns_zone_by_domain(client, "cariad.engineering")

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=2,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected

    requests.assert_all_called()


def test_get_dns_zone_by_domain__no_exact_match(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` returns `None` for partial matches."""

    expect_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Domain": "notcariad.engineering",
                "Id": 1,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
        ],
        has_more_items=True,
    )

    expect_page(
        requests,
        "cariad.engineering",
        2,
        [
            {
                "Domain": "www.cariad.engineering",
                "Id": 2,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
        ],
    )

    with patch("hutch.client.requests", requests):
        zone = get_dns_zone_by_domain(client, "cariad.engineering")

    assert zone is None

    requests.assert_all_called()


def test_get_dns_zone_by_domain__none(client: Client, requests: FriendRequest) -> None:
    """Test that `get_dns_zone_by_domain` returns `None` for no match."""

    expect_page(
        requests,
        "cariad.engineering",
        1,
        [],
    )

    with patch("hutch.client.requests", requests):
        zone = get_dns_zone_by_domain(client, "cariad.engineering")

    assert zone is None

    requests.assert_all_called()


def test_get_dns_zone_by_domain__null_items(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` returns `None` for a null list of zones."""

    expect_page(
        requests,
        "cariad.engineering",
        1,
        None,
    )

    with patch("hutch.client.requests", requests):
        zone = get_dns_zone_by_domain(client, "cariad.engineering")

    assert zone is None

    requests.assert_all_called()


def test_get_dns_zone_by_domain__null_domain(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` skips zones with a null domain."""

    expect_page(
        requests,
        "cariad.engineering",
        1,
        [
            {
                "Domain": None,
                "Id": 1,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
            {
                "Domain": "cariad.engineering",
                "Id": 2,
                "Nameserver1": "kiki.bunny.net",
                "Nameserver2": "coco.bunny.net",
            },
        ],
    )

    with patch("hutch.client.requests", requests):
        zone = get_dns_zone_by_domain(client, "cariad.engineering")

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=2,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected

    requests.assert_all_called()
