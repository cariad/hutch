from unittest.mock import Mock, call

from ansiscape import bright_green, bright_red, yellow
from pytest import CaptureFixture, raises

from hutch.exceptions import BunnyError
from hutch.handle import handle
from hutch.models import DnsRecord, DnsZone, PullZone, StorageZone
from hutch.return_code import ReturnCode


def test_handle__change_failed(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` stops at a change that fails, and reports it and the changes deployed before it."""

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
    mock_bunny.set_force_ssl.side_effect = [
        None,
        BunnyError(message="bunny.net is unwell"),
    ]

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
    ]

    expected_err = (
        f"[1/6] Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        f"[2/6] Let {yellow('cariad.engineering')}'s redirect handle HTTP\n"
        "\n"
        "This change failed, and might be partly deployed:\n"
        "\n"
        f"  {yellow('~')} Let {yellow('cariad.engineering')}'s redirect handle HTTP\n"
        "\n"
        "bunny.net is unwell\n"
        "\n"
        "These changes were deployed before it:\n"
        "\n"
        f"  {yellow('~')} Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        "\n"
        "Run Hutch again to see what's left.\n"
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
    )

    assert captured.err == expected_err
    assert captured.out == expected_out
    assert mock_bunny.method_calls == expected_calls
    assert return_code == ReturnCode.UNHANDLED_ERROR


def test_handle__change_failed__first(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` reports no deployed changes when the first change fails."""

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
    mock_bunny.set_force_ssl.side_effect = BunnyError(message="bunny.net is unwell")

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
    ]

    expected_err = (
        f"[1/6] Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        "\n"
        "This change failed, and might be partly deployed:\n"
        "\n"
        f"  {yellow('~')} Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        "\n"
        "bunny.net is unwell\n"
        "\n"
        "Run Hutch again to see what's left.\n"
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
    )

    assert captured.err == expected_err
    assert captured.out == expected_out
    assert mock_bunny.method_calls == expected_calls
    assert return_code == ReturnCode.UNHANDLED_ERROR


def test_handle__interrupted(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` stops at a change the user interrupts, and reports it and the changes deployed before it."""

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
    mock_bunny.set_force_ssl.side_effect = [
        None,
        KeyboardInterrupt(),
    ]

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
    ]

    expected_err = (
        f"[1/6] Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        f"[2/6] Let {yellow('cariad.engineering')}'s redirect handle HTTP\n"
        "\n"
        "This change failed, and might be partly deployed:\n"
        "\n"
        f"  {yellow('~')} Let {yellow('cariad.engineering')}'s redirect handle HTTP\n"
        "\n"
        "You interrupted it.\n"
        "\n"
        "These changes were deployed before it:\n"
        "\n"
        f"  {yellow('~')} Enforce HTTPS on {yellow('www.cariad.engineering')}\n"
        "\n"
        "Run Hutch again to see what's left.\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls
    assert return_code == ReturnCode.UNHANDLED_ERROR


def test_handle__read_failed(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` raises a failure to read from bunny.net, printing and asking nothing."""

    mock_bunny.get_dns_records.side_effect = BunnyError(message="bunny.net is unwell")

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    with raises(BunnyError) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.list_pull_zones(),
        call.list_storage_zones(),
        call.get_dns_records(1),
    ]

    assert captured.err == ""
    assert captured.out == ""
    assert mock_bunny.method_calls == expected
    assert mock_confirm.call_count == 0
    assert str(ex.value) == "bunny.net is unwell"
