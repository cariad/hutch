from unittest.mock import Mock, call

from ansiscape import bright_green, yellow
from pytest import CaptureFixture, mark, param

from hutch.models import DnsRecord, PullZone
from hutch.stages import ensure_dns_records
from hutch.website import Website
from tests.models import make_dns_record


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_ensure_dns_records(
    capsys: CaptureFixture[str],
    deploy: bool,
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_dns_records` changes nothing when both domains point at the pull zone."""

    mock_bunny.get_dns_records.return_value = dns_records

    ensure_dns_records(
        mock_bunny,
        website,
        pull_zone,
        deploy=deploy,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.get_dns_records(1),
    ]

    expected_err = (
        f"Reading {domain}'s DNS records... {bright_green('OK')}\n"
        f"Pointing {domain} at pull zone... {bright_green('OK')}\n"
        f"Pointing {redirecting_domain} at pull zone... {bright_green('OK')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_dns_records__deploy_accelerated(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_dns_records` replaces an accelerated CNAME record with an unaccelerated one."""

    mock_bunny.get_dns_records.return_value = [
        make_dns_record(
            11,
            "",
            "cariad-engineering-20261205123456.b-cdn.net",
            accelerated=True,
        ),
        dns_records[1],
    ]

    ensure_dns_records(
        mock_bunny,
        website,
        pull_zone,
        deploy=True,
    )

    expected = [
        call.get_dns_records(1),
        call.delete_dns_record(1, 11),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
    ]

    assert mock_bunny.method_calls == expected


def test_ensure_dns_records__deploy_conflicts(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_dns_records` removes each domain's conflicting records before creating its CNAME record."""

    mock_bunny.get_dns_records.return_value = [
        make_dns_record(24, "www", "example.com"),
        make_dns_record(23, "", "v=spf1 -all", record_type=3),
        make_dns_record(22, "", "2001:db8::1", record_type=1),
        make_dns_record(21, "", "1.2.3.4", record_type=0),
        make_dns_record(25, "blog", "5.6.7.8", record_type=0),
        make_dns_record(26, None, "9.10.11.12", record_type=0),
    ]

    ensure_dns_records(
        mock_bunny,
        website,
        pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.get_dns_records(1),
        call.delete_dns_record(1, 21),
        call.delete_dns_record(1, 22),
        call.delete_dns_record(1, 26),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.delete_dns_record(1, 24),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
    ]

    expected_err = (
        f"Reading {domain}'s DNS records... {bright_green('OK')}\n"
        f"Removing A record 1.2.3.4 from {domain}... {bright_green('REMOVED')}\n"
        f"Removing AAAA record 2001:db8::1 from {domain}... "
        f"{bright_green('REMOVED')}\n"
        f"Removing A record 9.10.11.12 from {domain}... {bright_green('REMOVED')}\n"
        f"Pointing {domain} at pull zone... {bright_green('CREATED')}\n"
        f"Removing CNAME record example.com from {redirecting_domain}... "
        f"{bright_green('REMOVED')}\n"
        f"Pointing {redirecting_domain} at pull zone... {bright_green('CREATED')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_dns_records__deploy_copy(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_dns_records` removes a copy of a CNAME record without creating another."""

    mock_bunny.get_dns_records.return_value = [
        make_dns_record(13, "", "Cariad-Engineering-20261205123456.b-cdn.net."),
        *dns_records,
    ]

    ensure_dns_records(
        mock_bunny,
        website,
        pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.get_dns_records(1),
        call.delete_dns_record(1, 13),
    ]

    expected_err = (
        f"Reading {domain}'s DNS records... {bright_green('OK')}\n"
        f"Removing CNAME record Cariad-Engineering-20261205123456.b-cdn.net. "
        f"from {domain}... {bright_green('REMOVED')}\n"
        f"Pointing {domain} at pull zone... {bright_green('OK')}\n"
        f"Pointing {redirecting_domain} at pull zone... {bright_green('OK')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_dns_records__deploy_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_dns_records` points both domains at a new pull zone."""

    ensure_dns_records(
        mock_bunny,
        website,
        new_pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.get_dns_records(1),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
    ]

    expected_err = (
        f"Reading {domain}'s DNS records... {bright_green('OK')}\n"
        f"Pointing {domain} at pull zone... {bright_green('CREATED')}\n"
        f"Pointing {redirecting_domain} at pull zone... {bright_green('CREATED')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_dns_records__deploy_new__www(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website_www: Website,
) -> None:
    """Test that `ensure_dns_records` points a `www` website's domain first, then its redirecting domain."""

    ensure_dns_records(
        mock_bunny,
        website_www,
        new_pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    domain = yellow("www.cariad.engineering")
    redirecting_domain = yellow("cariad.engineering")

    expected_calls = [
        call.get_dns_records(1),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
    ]

    expected_err = (
        f"Reading {redirecting_domain}'s DNS records... {bright_green('OK')}\n"
        f"Pointing {domain} at pull zone... {bright_green('CREATED')}\n"
        f"Pointing {redirecting_domain} at pull zone... {bright_green('CREATED')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_dns_records__preview_conflicts(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_dns_records` previews removing conflicting records without removing them."""

    mock_bunny.get_dns_records.return_value = [
        make_dns_record(21, "", "1.2.3.4", record_type=0),
        make_dns_record(22, "", "2001:db8::1", record_type=1),
        make_dns_record(24, "www", "example.com"),
    ]

    ensure_dns_records(
        mock_bunny,
        website,
        pull_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.get_dns_records(1),
    ]

    expected_err = (
        f"Reading {domain}'s DNS records... {bright_green('OK')}\n"
        f"Removing A record 1.2.3.4 from {domain}... {yellow('WOULD REMOVE')}\n"
        f"Removing AAAA record 2001:db8::1 from {domain}... "
        f"{yellow('WOULD REMOVE')}\n"
        f"Pointing {domain} at pull zone... {yellow('WOULD CREATE')}\n"
        f"Removing CNAME record example.com from {redirecting_domain}... "
        f"{yellow('WOULD REMOVE')}\n"
        f"Pointing {redirecting_domain} at pull zone... {yellow('WOULD CREATE')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_dns_records__preview_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_dns_records` previews pointing both domains without creating records."""

    ensure_dns_records(
        mock_bunny,
        website,
        new_pull_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.get_dns_records(1),
    ]

    expected_err = (
        f"Reading {domain}'s DNS records... {bright_green('OK')}\n"
        f"Pointing {domain} at pull zone... {yellow('WOULD CREATE')}\n"
        f"Pointing {redirecting_domain} at pull zone... {yellow('WOULD CREATE')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls
