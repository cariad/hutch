from unittest.mock import ANY, Mock, call

from ansiscape import bright_green, bright_red, yellow
from pytest import CaptureFixture

from hutch.edge_rules import make_content_type_edge_rule, make_redirect_edge_rule
from hutch.handle import handle
from hutch.models import (
    DnsRecord,
    DnsZone,
    PullZone,
    PullZoneEdgeRule,
    StorageZone,
)
from hutch.return_code import ReturnCode
from tests.models import make_dns_record, make_edge_rule, make_hostname


def test_handle__asks_after_reading(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    mock_print_plan: Mock,
) -> None:
    """Test that `handle` reads everything from bunny.net, then prints the plan, then asks, then makes its first change."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    order = Mock()
    order.attach_mock(mock_bunny, "bunny")
    order.attach_mock(mock_confirm, "confirm")
    order.attach_mock(mock_print_plan, "print_plan")

    handle(mock_bunny, "cariad.engineering")

    first_calls = order.mock_calls[:7]

    expected = [
        call.bunny.get_dns_zone_by_domain("cariad.engineering"),
        call.bunny.list_pull_zones(),
        call.bunny.list_storage_zones(),
        call.bunny.get_dns_records(1),
        call.print_plan("cariad.engineering", ANY),
        call.confirm(),
        call.bunny.create_storage_zone_for_domain("cariad.engineering"),
    ]

    assert first_calls == expected
    assert mock_confirm.call_count == 1


def test_handle__declined(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` changes nothing when the user declines a new website's changes."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_confirm.return_value = False

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    return_code = handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    assert captured.err == "Nothing was changed.\n"
    assert mock_bunny.method_calls == expected
    assert mock_confirm.call_count == 1
    assert return_code == ReturnCode.NOT_CONFIRMED


def test_handle__declined__drifted(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    new_storage_zone: StorageZone,
    pull_zone: PullZone,
) -> None:
    """Test that `handle` changes nothing when the user declines the changes to a website that needs some."""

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

    mock_confirm.return_value = False

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    return_code = handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    assert captured.err == "Nothing was changed.\n"
    assert mock_bunny.method_calls == expected
    assert mock_confirm.call_count == 1
    assert return_code == ReturnCode.NOT_CONFIRMED


def test_handle__declined__flipped_to_www(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` only prints the plan when the user declines to swap a deployed website's domains."""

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

    mock_confirm.return_value = False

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
    ]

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
    )

    assert captured.err == "Nothing was changed.\n"
    assert captured.out == expected_out
    assert mock_bunny.method_calls == expected_calls
    assert mock_confirm.call_count == 1
    assert return_code == ReturnCode.NOT_CONFIRMED
