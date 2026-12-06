from unittest.mock import Mock, call

from ansiscape import yellow
from pytest import CaptureFixture, mark, param, raises

from hutch.exceptions import ProblemFound
from hutch.handle import handle
from hutch.models import DnsRecord, DnsZone, PullZone, StorageZone
from hutch.printing import render
from hutch.problem_slug import ProblemSlug


def test_handle__closest_dns_zone(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` uses a subdomain's own DNS zone over its parent's."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="blog.cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, "blog.cariad.engineering")

    expected = [call("blog.cariad.engineering")]

    assert mock_bunny.get_dns_zone_by_domain.call_args_list == expected
    assert mock_get_nameservers.call_args_list == expected


def test_handle__no_dns_zone(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` fails, printing nothing, when the domain has no DNS zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = None

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE
    assert mock_confirm.call_count == 0


def test_handle__no_dns_zone__subdomain(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` looks for a subdomain's DNS zone, then its parent's."""

    mock_bunny.get_dns_zone_by_domain.return_value = None

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "blog.cariad.engineering")

    expected = [
        call.get_dns_zone_by_domain("blog.cariad.engineering"),
        call.get_dns_zone_by_domain("cariad.engineering"),
    ]

    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE
    assert mock_bunny.method_calls == expected


@mark.parametrize(
    ("nameserver1", "nameserver2"),
    [
        param("", "", id="both empty"),
        param(None, "coco.bunny.net", id="first missing"),
        param("kiki.bunny.net", None, id="second missing"),
    ],
)
def test_handle__no_dns_zone_nameservers(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    nameserver1: str | None,
    nameserver2: str | None,
) -> None:
    """Test that `handle` fails, printing nothing, when bunny.net doesn't give the DNS zone's nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1=nameserver1,
        Nameserver2=nameserver2,
    )

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE_NAMESERVERS
    assert mock_confirm.call_count == 0
    assert mock_get_nameservers.call_count == 0


def test_handle__no_dns_zone_nameservers__subdomain(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` names the DNS zone's domain when bunny.net doesn't give its nameservers."""

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1=None,
            Nameserver2=None,
        ),
    ]

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "blog.cariad.engineering")

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs to know the nameservers of cariad.engineering's bunny.net DNS "
        "zone, but bunny.net didn't give them."
    )

    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE_NAMESERVERS
    assert explanation == expected


def test_handle__normalises_domain(
    capsys: CaptureFixture[str],
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
) -> None:
    """Test that `handle` looks for the DNS zone of, and names, a domain in lower case without its trailing dot."""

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

    handle(mock_bunny, "Cariad.Engineering.")

    captured = capsys.readouterr()

    expected_calls = [call("cariad.engineering")]
    expected_out = f"{yellow('cariad.engineering')} is up to date.\n"

    assert captured.out == expected_out
    assert mock_bunny.get_dns_zone_by_domain.call_args_list == expected_calls
