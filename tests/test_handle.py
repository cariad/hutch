from unittest.mock import Mock, call

from dns.exception import DNSException
from pydantic import ValidationError
from pytest import mark, raises

from hutch.configuration import Configuration
from hutch.exceptions import StepFailed
from hutch.handle import handle
from hutch.models import DnsZone, PullZone, StorageZone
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


def test_handle__deploy_new_pull_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy: Request,
) -> None:
    """Test that `handle` deploys a new storage zone and pull zone for the domain."""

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

    handle(mock_bunny, request_deploy)

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.get_pull_zone_by_domain("cariad.engineering"),
        call.create_storage_zone_for_domain("cariad.engineering"),
        call.create_pull_zone("cariad.engineering", 123),
        call.create_cname_record(1, "", "cariadengineering-20261205123456.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariadengineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.enforce_ssl(456, "cariad.engineering"),
        call.redirect_hostname(
            456,
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        call.redirect_hostname(
            456,
            "cariadengineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        call.set_content_type(456, "webmanifest", "application/manifest+json"),
        call.cache_for_one_year(456, "css"),
        call.cache_for_one_year(456, "webp"),
        call.cache_for_one_year(456, "woff2"),
    ]

    assert mock_bunny.method_calls == expected


def test_handle__existing_pull_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy: Request,
) -> None:
    """Test that `handle` doesn't create zones when the domain has a pull zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone_by_domain.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="cariad-engineering",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

    mock_bunny.add_pull_zone_hostname.assert_not_called()
    mock_bunny.cache_for_one_year.assert_not_called()
    mock_bunny.create_cname_record.assert_not_called()
    mock_bunny.create_pull_zone.assert_not_called()
    mock_bunny.create_storage_zone_for_domain.assert_not_called()
    mock_bunny.enforce_ssl.assert_not_called()
    mock_bunny.load_free_certificate.assert_not_called()
    mock_bunny.redirect_hostname.assert_not_called()
    mock_bunny.set_content_type.assert_not_called()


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


def test_handle__preview_new_pull_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` doesn't create zones when previewing a new pull zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_preview)

    mock_bunny.add_pull_zone_hostname.assert_not_called()
    mock_bunny.cache_for_one_year.assert_not_called()
    mock_bunny.create_cname_record.assert_not_called()
    mock_bunny.create_pull_zone.assert_not_called()
    mock_bunny.create_storage_zone_for_domain.assert_not_called()
    mock_bunny.enforce_ssl.assert_not_called()
    mock_bunny.load_free_certificate.assert_not_called()
    mock_bunny.redirect_hostname.assert_not_called()
    mock_bunny.set_content_type.assert_not_called()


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
