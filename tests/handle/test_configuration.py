from unittest.mock import Mock, call

from pydantic import ValidationError
from pytest import raises

from hutch.configuration import Configuration
from hutch.exceptions import StepFailed
from hutch.handle import handle
from hutch.models import DnsZone, PullZone, StorageZone
from hutch.problem_slug import ProblemSlug
from hutch.request import Request


def test_handle__configured_content_types(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy: Request,
) -> None:
    """Test that `handle` sets configured content types, overriding Hutch's own."""

    mock_bunny.create_pull_zone.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="cariadengineering-20261205123456",
    )

    mock_bunny.create_storage_zone_for_domain.return_value = StorageZone(
        Id=123,
        Name="cariad-engineering",
    )

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    mock_load_config.return_value = Configuration(
        content_types={
            "mjs": "text/javascript",
            "webmanifest": "application/json",
        },
    )

    handle(mock_bunny, request_deploy)

    expected = [
        call(456, "mjs", "text/javascript"),
        call(456, "webmanifest", "application/json"),
    ]

    assert mock_bunny.set_content_type.call_args_list == expected


def test_handle__configured_immutable(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy: Request,
) -> None:
    """Test that `handle` caches configured immutable files as well as Hutch's own."""

    mock_bunny.create_pull_zone.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="cariadengineering-20261205123456",
    )

    mock_bunny.create_storage_zone_for_domain.return_value = StorageZone(
        Id=123,
        Name="cariad-engineering",
    )

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    mock_load_config.return_value = Configuration(
        immutable={
            "svg",
        },
    )

    handle(mock_bunny, request_deploy)

    expected = [
        call(456, "css"),
        call(456, "svg"),
        call(456, "webp"),
        call(456, "woff2"),
    ]

    assert mock_bunny.cache_for_one_year.call_args_list == expected


def test_handle__invalid_configuration(
    configuration_validation_error: ValidationError,
    mock_bunny: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` fails first when the configuration is invalid."""

    mock_load_config.side_effect = configuration_validation_error

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION
    mock_bunny.get_dns_zone_by_domain.assert_not_called()


def test_handle__invalid_configuration__unreadable(
    mock_bunny: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` fails when the configuration file can't be read."""

    mock_load_config.side_effect = PermissionError(
        13,
        "Permission denied",
        "hutch.json",
    )

    with raises(StepFailed) as ex:
        handle(mock_bunny, request_preview)

    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION
