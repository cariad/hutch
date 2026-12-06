from unittest.mock import Mock, call

from dns.exception import DNSException
from pytest import CaptureFixture, raises

from hutch.exceptions import ProblemFound
from hutch.handle import handle
from hutch.models import DnsZone
from hutch.printing import render
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def test_handle(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` succeeds when the domain uses its DNS zone's nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    return_code = handle(mock_bunny, "cariad.engineering")

    expected = [call("cariad.engineering")]

    assert mock_bunny.get_dns_zone_by_domain.call_args_list == expected
    assert mock_get_nameservers.call_args_list == expected
    assert return_code == ReturnCode.SUCCESS


def test_handle__nameserver_lookup_failed(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` fails, printing nothing, when the nameserver lookup fails."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.side_effect = DNSException("The DNS operation timed out.")

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()
    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs to check cariad.engineering's nameservers, but couldn't look "
        "them up.\n"
        "\n"
        "The DNS operation timed out."
    )

    assert captured.err == ""
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.NAMESERVER_LOOKUP_FAILED
    assert explanation == expected
    assert mock_confirm.call_count == 0


def test_handle__nameserver_lookup_failed__subdomain(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` names the DNS zone's domain when its nameserver lookup fails."""

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_get_nameservers.side_effect = DNSException("The DNS operation timed out.")

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "blog.cariad.engineering")

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs to check cariad.engineering's nameservers, but couldn't look "
        "them up.\n"
        "\n"
        "The DNS operation timed out."
    )

    assert ex.value.problem.slug is ProblemSlug.NAMESERVER_LOOKUP_FAILED
    assert explanation == expected


def test_handle__nameservers_not_set(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` fails, printing nothing, when the domain uses other nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("ns1.example.com", "ns2.example.com")

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()
    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
        "kiki.bunny.net, but it uses ns1.example.com and ns2.example.com."
    )

    expected_calls = [call.get_dns_zone_by_domain("cariad.engineering")]

    assert captured.err == ""
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.NAMESERVERS_NOT_SET
    assert explanation == expected
    assert mock_bunny.method_calls == expected_calls
    assert mock_confirm.call_count == 0


def test_handle__nameservers_not_set__subdomain(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` names the DNS zone's domain when its nameservers aren't set."""

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_get_nameservers.return_value = ("ns1.example.com", "ns2.example.com")

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "blog.cariad.engineering")

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
        "kiki.bunny.net, but it uses ns1.example.com and ns2.example.com."
    )

    assert ex.value.problem.slug is ProblemSlug.NAMESERVERS_NOT_SET
    assert explanation == expected


def test_handle__no_nameservers(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` fails when the domain has no nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ()

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    assert ex.value.problem.slug is ProblemSlug.NAMESERVERS_NOT_SET
