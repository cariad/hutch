from unittest.mock import Mock, call

from hutch.change import Change
from hutch.configuration import Configuration
from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.models import (
    DnsRecord,
    PullZone,
    PullZoneSettings,
    StorageZone,
    UpdateStorageZone,
)
from hutch.planning import make_plan
from hutch.resources import Resources
from hutch.website import Website
from tests.plans import apply_plan, describe_plan


def test_make_plan(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `make_plan` plans nothing for a deployed website."""

    plan = make_plan(
        Configuration(),
        website,
        pull_zone,
        storage_zone,
        dns_records,
    )

    apply_plan(plan, mock_bunny, resources)

    assert mock_bunny.method_calls == []
    assert plan == ()


def test_make_plan__configuration(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `make_plan` plans the edge rules that the configuration asks for."""

    configuration = Configuration(
        content_types={
            "ttf": "font/ttf",
        },
    )

    plan = make_plan(
        configuration,
        website,
        pull_zone,
        storage_zone,
        dns_records,
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Serve .ttf files as font/ttf"),
    ]

    expected_calls = [
        call.add_edge_rule(456, make_content_type_edge_rule("ttf", "font/ttf")),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_make_plan__new_website(
    missing_resources: Resources,
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    pull_zone_settings: PullZoneSettings,
    website: Website,
) -> None:
    """Test that `make_plan` plans everything, in order, for a website with nothing yet."""

    plan = make_plan(Configuration(), website, None, None, [])

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, missing_resources)

    expected = [
        (Change.CREATE, "Create a storage zone"),
        (Change.CREATE, "Create a pull zone"),
        (Change.CREATE, "Point cariad.engineering at the pull zone"),
        (Change.CREATE, "Point www.cariad.engineering at the pull zone"),
        (Change.CREATE, "Add cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for cariad.engineering"),
        (Change.CREATE, "Add www.cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for www.cariad.engineering"),
        (Change.CREATE, "Redirect www.cariad.engineering to cariad.engineering"),
        (
            Change.CREATE,
            "Redirect the pull zone's b-cdn.net hostname to cariad.engineering",
        ),
        (Change.CREATE, "Serve .webmanifest files as application/manifest+json"),
        (Change.CREATE, "Make .css files immutable"),
        (Change.CREATE, "Make .webp files immutable"),
        (Change.CREATE, "Make .woff2 files immutable"),
    ]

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
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    expected_calls = [
        call.create_storage_zone_for_domain("cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
        call.create_pull_zone("cariad.engineering", pull_zone_settings),
        call.create_cname_record(
            1,
            "",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        *(call.add_edge_rule(456, edge_rule) for edge_rule in expected_edge_rules),
    ]

    assert described == expected
    assert missing_resources.pull_zone == new_pull_zone
    assert missing_resources.storage_zone == new_storage_zone
    assert mock_bunny.method_calls == expected_calls
