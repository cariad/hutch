from unittest.mock import Mock

from dns.exception import DNSException
from pytest import raises

from hutch.exceptions import StepFailed
from hutch.handle import handle
from hutch.models import DnsZone
from hutch.printing import render
from hutch.problem_slug import ProblemSlug
from hutch.request import Request
from hutch.return_code import ReturnCode


def test_handle(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` succeeds when the domain uses its DNS zone's nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    return_code = handle(mock_bunny, request_preview)

    assert return_code == ReturnCode.SUCCESS

    mock_bunny.get_dns_zone_by_domain.assert_called_once_with("cariad.engineering")
    mock_get_nameservers.assert_called_once_with("cariad.engineering")


def test_handle__nameserver_lookup_failed(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` fails when the nameserver lookup fails."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.side_effect = DNSException("The DNS operation timed out.")

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs to check cariad.engineering's nameservers, but couldn't look "
        "them up.\n"
        "\n"
        "The DNS operation timed out."
    )

    assert explanation == expected
    assert ex.value.problem.slug is ProblemSlug.NAMESERVER_LOOKUP_FAILED


def test_handle__nameserver_lookup_failed__subdomain(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview_subdomain: Request,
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

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview_subdomain)

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs to check cariad.engineering's nameservers, but couldn't look "
        "them up.\n"
        "\n"
        "The DNS operation timed out."
    )

    assert explanation == expected
    assert ex.value.problem.slug is ProblemSlug.NAMESERVER_LOOKUP_FAILED


def test_handle__nameservers_not_set(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` fails when the domain uses other nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("ns1.example.com", "ns2.example.com")

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
        "kiki.bunny.net, but it uses ns1.example.com and ns2.example.com."
    )

    assert explanation == expected
    assert ex.value.problem.slug is ProblemSlug.NAMESERVERS_NOT_SET


def test_handle__nameservers_not_set__subdomain(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview_subdomain: Request,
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

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview_subdomain)

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
        "kiki.bunny.net, but it uses ns1.example.com and ns2.example.com."
    )

    assert explanation == expected
    assert ex.value.problem.slug is ProblemSlug.NAMESERVERS_NOT_SET


def test_handle__no_nameservers(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` fails when the domain has no nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ()

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    assert ex.value.problem.slug is ProblemSlug.NAMESERVERS_NOT_SET
