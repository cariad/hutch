from unittest.mock import Mock, call

from pytest import raises

from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.exceptions import StepFailed
from hutch.handle import handle
from hutch.models import (
    DnsRecord,
    DnsZone,
    PullZone,
    PullZoneEdgeRule,
    PullZoneSettings,
    StorageZone,
    UpdateStorageZone,
)
from hutch.problem_slug import ProblemSlug
from hutch.request import Request
from tests.models import make_dns_record, make_edge_rule, make_hostname


def test_handle__deploy_converged(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    request_deploy: Request,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` changes nothing when deploying a website that needs no changes."""

    mock_bunny.get_dns_records.return_value = dns_records

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone.return_value = pull_zone
    mock_bunny.list_pull_zones.return_value = [pull_zone]
    mock_bunny.list_storage_zones.return_value = [storage_zone]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    assert mock_bunny.method_calls == expected


def test_handle__deploy_domains_in_different_pull_zones(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    request_deploy: Request,
) -> None:
    """Test that `handle` fails when the website's domains are hostnames of different pull zones."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.list_pull_zones.return_value = [
        pull_zone.model_copy(
            update={
                "Hostnames": [
                    make_hostname(20, "cariad.engineering"),
                ],
            },
        ),
        pull_zone.model_copy(
            update={
                "Hostnames": [
                    make_hostname(30, "www.cariad.engineering"),
                ],
                "Id": 789,
            },
        ),
    ]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_deploy)

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
    ]

    assert ex.value.problem.slug is ProblemSlug.DOMAINS_IN_DIFFERENT_PULL_ZONES
    assert mock_bunny.method_calls == expected


def test_handle__deploy_drifted(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_storage_zone: StorageZone,
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    request_deploy: Request,
) -> None:
    """Test that `handle` changes only what differs when deploying a website that needs changes."""

    drifted = pull_zone.model_copy(
        update={
            "CacheErrorResponses": True,
            "EdgeRules": [
                *edge_rules[1:],
                make_edge_rule(
                    make_content_type_edge_rule("mjs", "text/javascript"),
                    "guid-10",
                ),
                make_edge_rule(
                    make_redirect_edge_rule(
                        "old.cariad.engineering",
                        "cariad.engineering",
                    ),
                    "guid-11",
                ),
            ],
            "Hostnames": [
                make_hostname(
                    10,
                    "cariad-engineering-20261205123456.b-cdn.net",
                    is_system_hostname=True,
                ),
                make_hostname(20, "cariad.engineering"),
                make_hostname(
                    30,
                    "www.cariad.engineering",
                    force_ssl=True,
                ),
            ],
        },
    )

    mock_bunny.get_dns_records.return_value = [
        make_dns_record(11, "", "elsewhere.example.com"),
    ]

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone.return_value = drifted
    mock_bunny.list_pull_zones.return_value = [drifted]
    mock_bunny.list_storage_zones.return_value = [new_storage_zone]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.update_pull_zone(456, pull_zone_settings),
        call.get_dns_records(1),
        call.delete_dns_record(1, 11),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.load_free_certificate("cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
        call.set_force_ssl(456, "www.cariad.engineering", force_ssl=False),
        call.delete_edge_rule(456, "guid-11"),
        call.add_edge_rule(
            456,
            make_redirect_edge_rule(
                "www.cariad.engineering",
                "cariad.engineering",
                except_acme_challenges=True,
            ),
        ),
        call.delete_edge_rule(456, "guid-10"),
    ]

    assert mock_bunny.method_calls == expected


def test_handle__deploy_flipped_to_www(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    request_deploy_www: Request,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` swaps the domains of a deployed website when its `www` domain is deployed."""

    mock_bunny.get_dns_records.return_value = dns_records

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_bunny.get_pull_zone.return_value = pull_zone
    mock_bunny.list_pull_zones.return_value = [pull_zone]
    mock_bunny.list_storage_zones.return_value = [storage_zone]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_www)

    expected = [
        call.get_dns_zone_by_domain("www.cariad.engineering"),
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.get_dns_records(1),
        call.set_force_ssl(456, "www.cariad.engineering", force_ssl=True),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=False),
        call.delete_edge_rule(456, "guid-1"),
        call.delete_edge_rule(456, "guid-2"),
        call.add_edge_rule(
            456,
            make_redirect_edge_rule(
                "cariad.engineering",
                "www.cariad.engineering",
                except_acme_challenges=True,
            ),
        ),
        call.add_edge_rule(
            456,
            make_redirect_edge_rule(
                "cariad-engineering-20261205123456.b-cdn.net",
                "www.cariad.engineering",
            ),
        ),
    ]

    assert mock_bunny.method_calls == expected


def test_handle__deploy_new(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone_settings: PullZoneSettings,
    request_deploy: Request,
) -> None:
    """Test that `handle` deploys a new website, redirecting its `www` domain to it."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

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
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.list_storage_zones(),
        call.create_storage_zone_for_domain("cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.create_pull_zone("cariad.engineering", pull_zone_settings),
        call.get_dns_records(1),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
        *[call.add_edge_rule(456, edge_rule) for edge_rule in expected_edge_rules],
    ]

    assert mock_bunny.method_calls == expected


def test_handle__deploy_new__subdomain(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    request_deploy_subdomain: Request,
) -> None:
    """Test that `handle` deploys a new subdomain in its parent's DNS zone, with a `www` redirect."""

    mock_bunny.create_pull_zone.return_value = new_pull_zone.model_copy(
        update={
            "Hostnames": [
                make_hostname(
                    10,
                    "blog-cariad-engineering-20261205123456.b-cdn.net",
                    is_system_hostname=True,
                ),
            ],
            "Name": "blog-cariad-engineering-20261205123456",
        },
    )

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_subdomain)

    expected_edge_rules = [
        make_redirect_edge_rule(
            "www.blog.cariad.engineering",
            "blog.cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "blog-cariad-engineering-20261205123456.b-cdn.net",
            "blog.cariad.engineering",
        ),
        make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    expected = [
        call.get_dns_zone_by_domain("blog.cariad.engineering"),
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.list_storage_zones(),
        call.create_storage_zone_for_domain("blog.cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.create_pull_zone("blog.cariad.engineering", pull_zone_settings),
        call.get_dns_records(1),
        call.create_cname_record(
            1,
            "blog",
            "blog-cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(
            1,
            "www.blog",
            "blog-cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "blog.cariad.engineering"),
        call.load_free_certificate("blog.cariad.engineering"),
        call.add_pull_zone_hostname(456, "www.blog.cariad.engineering"),
        call.load_free_certificate("www.blog.cariad.engineering"),
        call.set_force_ssl(456, "blog.cariad.engineering", force_ssl=True),
        *[call.add_edge_rule(456, edge_rule) for edge_rule in expected_edge_rules],
    ]

    assert mock_bunny.method_calls == expected


def test_handle__deploy_new__www(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone_settings: PullZoneSettings,
    request_deploy_www: Request,
) -> None:
    """Test that `handle` deploys a new `www` website, redirecting the apex domain to it."""

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_www)

    expected_edge_rules = [
        make_redirect_edge_rule(
            "cariad.engineering",
            "www.cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "www.cariad.engineering",
        ),
        make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    expected = [
        call.get_dns_zone_by_domain("www.cariad.engineering"),
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.list_storage_zones(),
        call.create_storage_zone_for_domain("www.cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.create_pull_zone("www.cariad.engineering", pull_zone_settings),
        call.get_dns_records(1),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.set_force_ssl(456, "www.cariad.engineering", force_ssl=True),
        *[call.add_edge_rule(456, edge_rule) for edge_rule in expected_edge_rules],
    ]

    assert mock_bunny.method_calls == expected


def test_handle__deploy_new__www_subdomain(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy_www_subdomain: Request,
) -> None:
    """Test that `handle` deploys a new `www` subdomain of a subdomain, redirecting the subdomain to it."""

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_www_subdomain)

    expected_cname_records = [
        call(1, "www.blog", "cariad-engineering-20261205123456.b-cdn.net"),
        call(1, "blog", "cariad-engineering-20261205123456.b-cdn.net"),
    ]

    expected_redirects = [
        call(
            456,
            make_redirect_edge_rule(
                "blog.cariad.engineering",
                "www.blog.cariad.engineering",
                except_acme_challenges=True,
            ),
        ),
        call(
            456,
            make_redirect_edge_rule(
                "cariad-engineering-20261205123456.b-cdn.net",
                "www.blog.cariad.engineering",
            ),
        ),
    ]

    assert mock_bunny.add_edge_rule.call_args_list[:2] == expected_redirects
    assert mock_bunny.create_cname_record.call_args_list == expected_cname_records
    mock_get_nameservers.assert_called_once_with("cariad.engineering")


def test_handle__deploy_unfinished_pull_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    request_deploy: Request,
) -> None:
    """Test that `handle` carries on with the pull zone that an unfinished deployment created."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone.return_value = new_pull_zone
    mock_bunny.list_pull_zones.return_value = [new_pull_zone]
    mock_bunny.list_storage_zones.return_value = [new_storage_zone]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

    expected = [
        call(456, "cariad.engineering"),
        call(456, "www.cariad.engineering"),
    ]

    assert mock_bunny.add_pull_zone_hostname.call_args_list == expected
    mock_bunny.create_pull_zone.assert_not_called()
    mock_bunny.create_storage_zone_for_domain.assert_not_called()
    mock_bunny.get_pull_zone.assert_called_once_with(456)


def test_handle__deploy_unfinished_storage_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_storage_zone: StorageZone,
    pull_zone_settings: PullZoneSettings,
    request_deploy: Request,
) -> None:
    """Test that `handle` carries on with the storage zone that an unfinished deployment created."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.list_storage_zones.return_value = [new_storage_zone]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

    expected = UpdateStorageZone(Custom404FilePath="/404.html")

    mock_bunny.create_pull_zone.assert_called_once_with(
        "cariad.engineering",
        pull_zone_settings,
    )

    mock_bunny.create_storage_zone_for_domain.assert_not_called()
    mock_bunny.update_storage_zone.assert_called_once_with(123, expected)


def test_handle__preview_drifted(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_storage_zone: StorageZone,
    pull_zone: PullZone,
    request_preview: Request,
) -> None:
    """Test that `handle` changes nothing when previewing a website that needs changes."""

    drifted = pull_zone.model_copy(
        update={
            "CacheErrorResponses": True,
            "EdgeRules": [
                *edge_rules[1:],
                make_edge_rule(
                    make_content_type_edge_rule("mjs", "text/javascript"),
                    "guid-10",
                ),
                make_edge_rule(
                    make_redirect_edge_rule(
                        "old.cariad.engineering",
                        "cariad.engineering",
                    ),
                    "guid-11",
                ),
            ],
            "Hostnames": [
                make_hostname(
                    10,
                    "cariad-engineering-20261205123456.b-cdn.net",
                    is_system_hostname=True,
                ),
                make_hostname(20, "cariad.engineering"),
                make_hostname(
                    30,
                    "www.cariad.engineering",
                    force_ssl=True,
                ),
            ],
        },
    )

    mock_bunny.get_dns_records.return_value = [
        make_dns_record(11, "", "elsewhere.example.com"),
    ]

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone.return_value = drifted
    mock_bunny.list_pull_zones.return_value = [drifted]
    mock_bunny.list_storage_zones.return_value = [new_storage_zone]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_preview)

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    assert mock_bunny.method_calls == expected


def test_handle__preview_flipped_to_www(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    request_preview_www: Request,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` changes nothing when previewing a deployed website at its `www` domain."""

    mock_bunny.get_dns_records.return_value = dns_records

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_bunny.get_pull_zone.return_value = pull_zone
    mock_bunny.list_pull_zones.return_value = [pull_zone]
    mock_bunny.list_storage_zones.return_value = [storage_zone]

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_preview_www)

    expected = [
        call.get_dns_zone_by_domain("www.cariad.engineering"),
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    assert mock_bunny.method_calls == expected


def test_handle__preview_new(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` changes nothing when previewing a new website."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_preview)

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    assert mock_bunny.method_calls == expected
