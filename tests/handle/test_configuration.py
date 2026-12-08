from unittest.mock import Mock, call

from hutch.configuration import Configuration
from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.handle import handle
from hutch.models import DnsZone


def test_handle__configured_content_types(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
) -> None:
    """Test that `handle` sets configured content types, overriding Hutch's own."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    configuration = Configuration(
        content_types={
            "mjs": "text/javascript",
            "webmanifest": "application/json",
        },
    )

    handle(mock_bunny, "cariad.engineering", configuration)

    expected_edge_rules = [
        make_redirect_edge_rule(
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        make_content_type_edge_rule("mjs", "text/javascript"),
        make_content_type_edge_rule("webmanifest", "application/json"),
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    expected = [call(456, edge_rule) for edge_rule in expected_edge_rules]

    assert mock_bunny.add_edge_rule.call_args_list == expected


def test_handle__configured_immutable(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
) -> None:
    """Test that `handle` caches configured immutable files instead of Hutch's own."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    configuration = Configuration(
        immutable={
            "svg",
        },
    )

    handle(mock_bunny, "cariad.engineering", configuration)

    expected_edge_rules = [
        make_redirect_edge_rule(
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        *make_immutable_edge_rules("svg"),
    ]

    expected = [call(456, edge_rule) for edge_rule in expected_edge_rules]

    assert mock_bunny.add_edge_rule.call_args_list == expected


def test_handle__maximum_edge_rules(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
) -> None:
    """Test that `handle` adds every edge rule at exactly the most allowed."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")
    configuration = Configuration(maximum_edge_rules=9)

    handle(mock_bunny, "cariad.engineering", configuration)

    assert mock_bunny.add_edge_rule.call_count == 9
