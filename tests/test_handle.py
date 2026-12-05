from unittest.mock import Mock

from pytest import raises

from hutch.exceptions import StepFailed
from hutch.handle import handle
from hutch.models import DnsZone
from hutch.problem_slug import ProblemSlug
from hutch.request import Request
from hutch.return_code import ReturnCode


def test_handle(
    mock_bunny: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` succeeds when the domain has a DNS zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    return_code = handle(mock_bunny, request_preview)

    assert return_code == ReturnCode.SUCCESS

    mock_bunny.get_dns_zone_by_domain.assert_called_once_with("cariad.engineering")


def test_handle__no_dns_zone(
    mock_bunny: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` fails when the domain has no DNS zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = None

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    assert ex.value.problem == ProblemSlug.NO_DNS_ZONE
