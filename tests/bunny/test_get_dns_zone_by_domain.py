from typing import Any

from friendrequest import FriendRequest
from pytest import mark

from hutch.bunny import Bunny
from hutch.models import DnsZone
from tests.responses import expect_dns_zone_page, make_dns_zone


@mark.parametrize(
    "domain",
    [
        "cariad.engineering",
        "Cariad.Engineering",
        "cariad.engineering.",
    ],
)
def test_get_dns_zone_by_domain(
    bunny: Bunny,
    domain: str,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` gets a DNS zone by domain."""

    # Every form of the domain is searched for in its normalised form.
    expect_dns_zone_page(
        requests,
        1,
        [
            make_dns_zone(dns_zone_id=1, domain="cariad.engineering"),
        ],
        search="cariad.engineering",
    )

    zone = bunny.get_dns_zone_by_domain(domain)

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected


def test_get_dns_zone_by_domain__exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` skips DNS zones that only partly match."""

    expect_dns_zone_page(
        requests,
        1,
        [
            make_dns_zone(dns_zone_id=1, domain="notcariad.engineering"),
            make_dns_zone(dns_zone_id=2, domain="www.cariad.engineering"),
            make_dns_zone(dns_zone_id=3, domain="cariad.engineering"),
        ],
    )

    zone = bunny.get_dns_zone_by_domain("cariad.engineering")

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=3,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected


def test_get_dns_zone_by_domain__later_page(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` finds a DNS zone on a later page."""

    expect_dns_zone_page(
        requests,
        1,
        [
            make_dns_zone(dns_zone_id=1, domain="notcariad.engineering"),
        ],
        has_more_items=True,
    )

    expect_dns_zone_page(
        requests,
        2,
        [
            make_dns_zone(dns_zone_id=2, domain="cariad.engineering"),
        ],
        has_more_items=True,
    )

    # No request for page 3 is expected, so the search must stop at the match.

    zone = bunny.get_dns_zone_by_domain("cariad.engineering")

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=2,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected


def test_get_dns_zone_by_domain__no_exact_match(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` returns `None` for partial matches."""

    expect_dns_zone_page(
        requests,
        1,
        [
            make_dns_zone(dns_zone_id=1, domain="notcariad.engineering"),
        ],
        has_more_items=True,
    )

    expect_dns_zone_page(
        requests,
        2,
        [
            make_dns_zone(dns_zone_id=2, domain="www.cariad.engineering"),
        ],
    )

    zone = bunny.get_dns_zone_by_domain("cariad.engineering")

    assert zone is None


@mark.parametrize(
    "items",
    [
        [],
        None,
    ],
)
def test_get_dns_zone_by_domain__no_items(
    bunny: Bunny,
    items: list[dict[str, Any]] | None,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` returns `None` for an empty or null list."""

    expect_dns_zone_page(
        requests,
        1,
        items,
    )

    zone = bunny.get_dns_zone_by_domain("cariad.engineering")

    assert zone is None


def test_get_dns_zone_by_domain__null_domain(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_zone_by_domain` skips DNS zones with a null domain."""

    expect_dns_zone_page(
        requests,
        1,
        [
            make_dns_zone(dns_zone_id=1, domain=None),
            make_dns_zone(dns_zone_id=2, domain="cariad.engineering"),
        ],
    )

    zone = bunny.get_dns_zone_by_domain("cariad.engineering")

    expected = DnsZone(
        Domain="cariad.engineering",
        Id=2,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert zone == expected
