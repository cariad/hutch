from unittest.mock import Mock, call

from pytest import mark, raises

from hutch.exceptions import StepFailed
from hutch.handle import handle
from hutch.models import DnsZone
from hutch.printing import render
from hutch.problem_slug import ProblemSlug
from hutch.request import Request


def test_handle__closest_dns_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview_subdomain: Request,
) -> None:
    """Test that `handle` uses a subdomain's own DNS zone over its parent's."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="blog.cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_preview_subdomain)

    mock_bunny.get_dns_zone_by_domain.assert_called_once_with("blog.cariad.engineering")
    mock_get_nameservers.assert_called_once_with("blog.cariad.engineering")


def test_handle__no_dns_zone(
    mock_bunny: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` fails when the domain has no DNS zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = None

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE


def test_handle__no_dns_zone__subdomain(
    mock_bunny: Mock,
    mock_load_config: Mock,
    request_preview_subdomain: Request,
) -> None:
    """Test that `handle` looks for a subdomain's DNS zone, then its parent's."""

    mock_bunny.get_dns_zone_by_domain.return_value = None

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview_subdomain)

    expected = [
        call("blog.cariad.engineering"),
        call("cariad.engineering"),
    ]

    assert mock_bunny.get_dns_zone_by_domain.call_args_list == expected
    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE


@mark.parametrize(
    ("nameserver1", "nameserver2"),
    [
        ("", ""),
        ("kiki.bunny.net", None),
        (None, "coco.bunny.net"),
    ],
)
def test_handle__no_dns_zone_nameservers(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    nameserver1: str | None,
    nameserver2: str | None,
    request_preview: Request,
) -> None:
    """Test that `handle` fails when bunny.net doesn't give the DNS zone's nameservers."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1=nameserver1,
        Nameserver2=nameserver2,
    )

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE_NAMESERVERS
    mock_get_nameservers.assert_not_called()


def test_handle__no_dns_zone_nameservers__subdomain(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview_subdomain: Request,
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

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview_subdomain)

    explanation = render(ex.value.problem.explanation)

    expected = (
        "Hutch needs to know the nameservers of cariad.engineering's bunny.net DNS "
        "zone, but bunny.net didn't give them."
    )

    assert explanation == expected
    assert ex.value.problem.slug is ProblemSlug.NO_DNS_ZONE_NAMESERVERS
