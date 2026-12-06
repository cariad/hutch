from unittest.mock import Mock, call

from pydantic import ValidationError
from pytest import CaptureFixture, raises

from hutch.configuration import Configuration
from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.exceptions import ProblemFound
from hutch.handle import handle
from hutch.models import DnsZone
from hutch.problem_slug import ProblemSlug


def test_handle__configured_content_types(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` sets configured content types, overriding Hutch's own."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    mock_load_config.return_value = Configuration(
        content_types={
            "mjs": "text/javascript",
            "webmanifest": "application/json",
        },
    )

    handle(mock_bunny, "cariad.engineering")

    expected_edge_rules = [
        make_redirect_edge_rule(
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        make_content_type_edge_rule("mjs", "text/javascript"),
        make_content_type_edge_rule("webmanifest", "application/json"),
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    expected = [call(456, edge_rule) for edge_rule in expected_edge_rules]

    assert mock_bunny.add_edge_rule.call_args_list == expected


def test_handle__configured_immutable(
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` caches configured immutable files as well as Hutch's own."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    mock_load_config.return_value = Configuration(
        immutable={
            "svg",
        },
    )

    handle(mock_bunny, "cariad.engineering")

    expected_edge_rules = [
        make_redirect_edge_rule(
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("svg"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    expected = [call(456, edge_rule) for edge_rule in expected_edge_rules]

    assert mock_bunny.add_edge_rule.call_args_list == expected


def test_handle__invalid_configuration(
    capsys: CaptureFixture[str],
    configuration_validation_error: ValidationError,
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` fails first, printing nothing, when the configuration is invalid."""

    mock_load_config.side_effect = configuration_validation_error

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION
    assert mock_bunny.method_calls == []
    assert mock_confirm.call_count == 0


def test_handle__invalid_configuration__unreadable(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    mock_confirm: Mock,
    mock_load_config: Mock,
) -> None:
    """Test that `handle` fails, printing nothing, when the configuration file can't be read."""

    mock_load_config.side_effect = PermissionError(
        13,
        "Permission denied",
        "hutch.json",
    )

    with raises(ProblemFound) as ex:
        handle(mock_bunny, "cariad.engineering")

    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION
    assert mock_bunny.method_calls == []
    assert mock_confirm.call_count == 0
