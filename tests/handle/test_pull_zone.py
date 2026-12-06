from unittest.mock import Mock, call

from ansiscape import bright_green, bright_red, yellow
from pytest import CaptureFixture, raises

from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.exceptions import ProblemFound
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
from hutch.return_code import ReturnCode
from tests.models import make_dns_record, make_edge_rule, make_hostname


def test_handle__domains_in_different_pull_zones(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
) -> None:
    """Test that `handle` fails, printing nothing, when the website's domains are hostnames of different pull zones."""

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

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
    ]

    assert captured.err == ""
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.DOMAINS_IN_DIFFERENT_PULL_ZONES
    assert mock_bunny.method_calls == expected
    assert mock_confirm.call_count == 0


def test_handle__drifted(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_storage_zone: StorageZone,
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `handle` plans and changes only what differs in a website that needs changes."""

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

    return_code = handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    expected_calls = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.get_dns_records(1),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.update_pull_zone(456, pull_zone_settings),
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
        call.update_edge_rule(
            456,
            "guid-10",
            make_redirect_edge_rule(
                "www.cariad.engineering",
                "cariad.engineering",
                except_acme_challenges=True,
            ),
        ),
    ]

    expected_err = (
        "[1/12] Serve /404.html when a file is missing\n"
        "[2/12] Reset the pull zone's settings\n"
        "[3/12] Remove CNAME record elsewhere.example.com from "
        f"{yellow('cariad.engineering')}\n"
        f"[4/12] Point {yellow('cariad.engineering')} at the pull zone\n"
        f"[5/12] Point {yellow('www.cariad.engineering')} at the pull zone\n"
        f"[6/12] Request a certificate for {yellow('cariad.engineering')}\n"
        f"[7/12] Request a certificate for {yellow('www.cariad.engineering')}\n"
        f"[8/12] Enforce HTTPS on {yellow('cariad.engineering')}\n"
        f"[9/12] Let {yellow('www.cariad.engineering')}'s redirect handle HTTP\n"
        "[10/12] Remove edge rule "
        '"Redirect old.cariad.engineering to cariad.engineering"\n'
        f"[11/12] Redirect {yellow('www.cariad.engineering')} to "
        f"{yellow('cariad.engineering')}\n"
        '[12/12] Remove edge rule "Serve .mjs files as text/javascript"\n'
    )

    expected_out = (
        f"Changes to {yellow('cariad.engineering')}:\n"
        "\n"
        f"  {yellow('~')} Serve /404.html when a file is missing\n"
        f"  {yellow('~')} Reset the pull zone's settings\n"
        f"  {bright_red('-')} Remove CNAME record elsewhere.example.com from "
        f"{yellow('cariad.engineering')}\n"
        f"  {bright_green('+')} Point {yellow('cariad.engineering')} at the pull zone\n"
        f"  {bright_green('+')} Point {yellow('www.cariad.engineering')} at the pull "
        "zone\n"
        f"  {bright_green('+')} Request a certificate for "
        f"{yellow('cariad.engineering')}\n"
        f"  {bright_green('+')} Request a certificate for "
        f"{yellow('www.cariad.engineering')}\n"
        f"  {yellow('~')} Enforce HTTPS on {yellow('cariad.engineering')}\n"
        f"  {yellow('~')} Let {yellow('www.cariad.engineering')}'s redirect handle "
        "HTTP\n"
        f"  {bright_red('-')} Remove edge rule "
        '"Redirect old.cariad.engineering to cariad.engineering"\n'
        f"  {bright_green('+')} Redirect {yellow('www.cariad.engineering')} to "
        f"{yellow('cariad.engineering')}\n"
        f"  {bright_red('-')} Remove edge rule "
        '"Serve .mjs files as text/javascript"\n'
        "\n"
        f"{yellow('cariad.engineering')} is deployed.\n"
    )

    assert captured.err == expected_err
    assert captured.out == expected_out
    assert mock_bunny.method_calls == expected_calls
    assert mock_confirm.call_count == 1
    assert return_code == ReturnCode.SUCCESS


def test_handle__flipped_to_www(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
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

    return_code = handle(mock_bunny, "www.cariad.engineering")

    captured = capsys.readouterr()

    expected_calls = [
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

    expected_err = (
        f"[1/6] Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        f"[2/6] Let {yellow('cariad.engineering')}'s redirect handle HTTP\n"
        "[3/6] Remove edge rule "
        '"Redirect www.cariad.engineering to cariad.engineering"\n'
        "[4/6] Remove edge rule "
        '"Redirect cariad-engineering-20261205123456.b-cdn.net to '
        'cariad.engineering"\n'
        f"[5/6] Redirect {yellow('cariad.engineering')} to "
        f"{yellow('www.cariad.engineering')}\n"
        "[6/6] Redirect the pull zone's b-cdn.net hostname to "
        f"{yellow('www.cariad.engineering')}\n"
    )

    expected_out = (
        f"Changes to {yellow('www.cariad.engineering')}:\n"
        "\n"
        f"  {yellow('~')} Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        f"  {yellow('~')} Let {yellow('cariad.engineering')}'s redirect handle HTTP\n"
        f"  {bright_red('-')} Remove edge rule "
        '"Redirect www.cariad.engineering to cariad.engineering"\n'
        f"  {bright_red('-')} Remove edge rule "
        '"Redirect cariad-engineering-20261205123456.b-cdn.net to '
        'cariad.engineering"\n'
        f"  {bright_green('+')} Redirect {yellow('cariad.engineering')} to "
        f"{yellow('www.cariad.engineering')}\n"
        f"  {bright_green('+')} Redirect the pull zone's b-cdn.net hostname to "
        f"{yellow('www.cariad.engineering')}\n"
        "\n"
        f"{yellow('www.cariad.engineering')} is deployed.\n"
    )

    assert captured.err == expected_err
    assert captured.out == expected_out
    assert mock_bunny.method_calls == expected_calls
    assert return_code == ReturnCode.SUCCESS


def test_handle__new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `handle` plans and deploys a new website, redirecting its `www` domain to it."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    return_code = handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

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

    expected_calls = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.list_storage_zones(),
        call.get_dns_records(1),
        call.create_storage_zone_for_domain("cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.create_pull_zone("cariad.engineering", pull_zone_settings),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        *[call.add_edge_rule(456, edge_rule) for edge_rule in expected_edge_rules],
    ]

    expected_err = (
        "[1/14] Create a storage zone\n"
        "[2/14] Create a pull zone\n"
        f"[3/14] Point {yellow('cariad.engineering')} at the pull zone\n"
        f"[4/14] Point {yellow('www.cariad.engineering')} at the pull zone\n"
        f"[5/14] Add {yellow('cariad.engineering')} to the pull zone\n"
        f"[6/14] Request a certificate for {yellow('cariad.engineering')}\n"
        f"[7/14] Add {yellow('www.cariad.engineering')} to the pull zone\n"
        f"[8/14] Request a certificate for {yellow('www.cariad.engineering')}\n"
        f"[9/14] Redirect {yellow('www.cariad.engineering')} to "
        f"{yellow('cariad.engineering')}\n"
        "[10/14] Redirect the pull zone's b-cdn.net hostname to "
        f"{yellow('cariad.engineering')}\n"
        f"[11/14] Serve {yellow('.webmanifest')} files as "
        f"{yellow('application/manifest+json')}\n"
        f"[12/14] Make {yellow('.css')} files immutable\n"
        f"[13/14] Make {yellow('.webp')} files immutable\n"
        f"[14/14] Make {yellow('.woff2')} files immutable\n"
    )

    expected_out = (
        f"Changes to {yellow('cariad.engineering')}:\n"
        "\n"
        f"  {bright_green('+')} Create a storage zone\n"
        f"  {bright_green('+')} Create a pull zone\n"
        f"  {bright_green('+')} Point {yellow('cariad.engineering')} at the pull zone\n"
        f"  {bright_green('+')} Point {yellow('www.cariad.engineering')} at the pull "
        "zone\n"
        f"  {bright_green('+')} Add {yellow('cariad.engineering')} to the pull zone\n"
        f"  {bright_green('+')} Request a certificate for "
        f"{yellow('cariad.engineering')}\n"
        f"  {bright_green('+')} Add {yellow('www.cariad.engineering')} to the pull "
        "zone\n"
        f"  {bright_green('+')} Request a certificate for "
        f"{yellow('www.cariad.engineering')}\n"
        f"  {bright_green('+')} Redirect {yellow('www.cariad.engineering')} to "
        f"{yellow('cariad.engineering')}\n"
        f"  {bright_green('+')} Redirect the pull zone's b-cdn.net hostname to "
        f"{yellow('cariad.engineering')}\n"
        f"  {bright_green('+')} Serve {yellow('.webmanifest')} files as "
        f"{yellow('application/manifest+json')}\n"
        f"  {bright_green('+')} Make {yellow('.css')} files immutable\n"
        f"  {bright_green('+')} Make {yellow('.webp')} files immutable\n"
        f"  {bright_green('+')} Make {yellow('.woff2')} files immutable\n"
        "\n"
        f"{yellow('cariad.engineering')} is deployed.\n"
    )

    assert captured.err == expected_err
    assert captured.out == expected_out
    assert mock_bunny.method_calls == expected_calls
    assert mock_confirm.call_count == 1
    assert return_code == ReturnCode.SUCCESS


def test_handle__new__subdomain(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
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

    return_code = handle(mock_bunny, "blog.cariad.engineering")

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
        call.get_dns_records(1),
        call.create_storage_zone_for_domain("blog.cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.create_pull_zone("blog.cariad.engineering", pull_zone_settings),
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
        call.set_force_ssl(456, "blog.cariad.engineering", force_ssl=True),
        call.add_pull_zone_hostname(456, "www.blog.cariad.engineering"),
        call.load_free_certificate("www.blog.cariad.engineering"),
        *[call.add_edge_rule(456, edge_rule) for edge_rule in expected_edge_rules],
    ]

    assert mock_bunny.method_calls == expected
    assert return_code == ReturnCode.SUCCESS


def test_handle__new__www(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone_settings: PullZoneSettings,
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

    return_code = handle(mock_bunny, "www.cariad.engineering")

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
        call.get_dns_records(1),
        call.create_storage_zone_for_domain("www.cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.create_pull_zone("www.cariad.engineering", pull_zone_settings),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.set_force_ssl(456, "www.cariad.engineering", force_ssl=True),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        *[call.add_edge_rule(456, edge_rule) for edge_rule in expected_edge_rules],
    ]

    assert mock_bunny.method_calls == expected
    assert return_code == ReturnCode.SUCCESS


def test_handle__new__www_subdomain(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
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

    handle(mock_bunny, "www.blog.cariad.engineering")

    redirects = mock_bunny.add_edge_rule.call_args_list[:2]

    expected_cname_records = [
        call(1, "www.blog", "cariad-engineering-20261205123456.b-cdn.net"),
        call(1, "blog", "cariad-engineering-20261205123456.b-cdn.net"),
    ]

    expected_nameserver_lookups = [call("cariad.engineering")]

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

    assert mock_bunny.create_cname_record.call_args_list == expected_cname_records
    assert mock_get_nameservers.call_args_list == expected_nameserver_lookups
    assert redirects == expected_redirects


def test_handle__unfinished_pull_zone(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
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

    handle(mock_bunny, "cariad.engineering")

    expected_hostnames = [
        call(456, "cariad.engineering"),
        call(456, "www.cariad.engineering"),
    ]

    expected_pull_zones = [call(456)]

    assert mock_bunny.add_pull_zone_hostname.call_args_list == expected_hostnames
    assert mock_bunny.create_pull_zone.call_count == 0
    assert mock_bunny.create_storage_zone_for_domain.call_count == 0
    assert mock_bunny.get_pull_zone.call_args_list == expected_pull_zones


def test_handle__unfinished_storage_zone(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_storage_zone: StorageZone,
    pull_zone_settings: PullZoneSettings,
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

    handle(mock_bunny, "cariad.engineering")

    expected_pull_zones = [call("cariad.engineering", pull_zone_settings)]

    expected_storage_zones = [
        call(123, UpdateStorageZone(Custom404FilePath="/404.html")),
    ]

    assert mock_bunny.create_pull_zone.call_args_list == expected_pull_zones
    assert mock_bunny.create_storage_zone_for_domain.call_count == 0
    assert mock_bunny.update_storage_zone.call_args_list == expected_storage_zones


def test_handle__up_to_date(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` changes nothing, and asks nothing, when a website needs no changes."""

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

    return_code = handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    expected_calls = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    expected_out = f"{yellow('cariad.engineering')} is up to date.\n"

    assert captured.err == ""
    assert captured.out == expected_out
    assert mock_bunny.method_calls == expected_calls
    assert mock_confirm.call_count == 0
    assert return_code == ReturnCode.SUCCESS
