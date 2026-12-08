from unittest.mock import Mock, call

from hutch.change import Change
from hutch.models import PullZone, StorageZone
from hutch.resources import Resources
from hutch.stages import plan_hostnames
from hutch.website import Website
from tests.models import make_hostname
from tests.plans import apply_plan, describe_plan


def test_plan_hostnames(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_hostnames` plans nothing when both domains are served."""

    plan = plan_hostnames(website, pull_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    assert described == []
    assert mock_bunny.method_calls == []


def test_plan_hostnames__new(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """
    Test that `plan_hostnames` adds both domains to a new pull zone.

    Each domain gets a certificate.
    """

    resources = Resources(
        pull_zone=new_pull_zone,
        storage_zone=new_storage_zone,
    )

    plan = plan_hostnames(website, new_pull_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Add cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for cariad.engineering"),
        (Change.CREATE, "Add www.cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for www.cariad.engineering"),
    ]

    expected_calls = [
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_hostnames__no_certificates(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_hostnames` requests certificates for hostnames that have none."""

    unfinished = pull_zone.model_copy(
        update={
            "Hostnames": [
                make_hostname(20, "cariad.engineering", force_ssl=True),
                make_hostname(30, "www.cariad.engineering"),
            ],
        },
    )

    plan = plan_hostnames(website, unfinished)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Request a certificate for cariad.engineering"),
        (Change.CREATE, "Request a certificate for www.cariad.engineering"),
    ]

    expected_calls = [
        call.load_free_certificate("cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_hostnames__no_hostnames(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_hostnames` adds both domains to a pull zone with none."""

    plan = plan_hostnames(
        website,
        pull_zone.model_copy(update={"Hostnames": None}),
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Add cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for cariad.engineering"),
        (Change.CREATE, "Add www.cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for www.cariad.engineering"),
    ]

    expected_calls = [
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_hostnames__no_pull_zone(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_hostnames` adds both domains to a pull zone not made yet."""

    resources = Resources(
        pull_zone=new_pull_zone,
        storage_zone=new_storage_zone,
    )

    plan = plan_hostnames(website, None)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Add cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for cariad.engineering"),
        (Change.CREATE, "Add www.cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for www.cariad.engineering"),
    ]

    expected_calls = [
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_hostnames__redirecting_domain_missing(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_hostnames` adds only the domain that the pull zone is missing."""

    unfinished = pull_zone.model_copy(
        update={
            "Hostnames": [
                make_hostname(
                    20,
                    "Cariad.Engineering",
                    force_ssl=True,
                    has_certificate=True,
                ),
            ],
        },
    )

    plan = plan_hostnames(website, unfinished)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Add www.cariad.engineering to the pull zone"),
        (Change.CREATE, "Request a certificate for www.cariad.engineering"),
    ]

    expected_calls = [
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_hostnames__www(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website_www: Website,
) -> None:
    """
    Test that `plan_hostnames` swaps which domain enforces HTTPS.

    This happens when the domains have swapped.
    """

    plan = plan_hostnames(website_www, pull_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.UPDATE, "Enforce HTTPS on www.cariad.engineering"),
        (Change.UPDATE, "Let cariad.engineering's redirect handle HTTP"),
    ]

    expected_calls = [
        call.set_force_ssl(456, "www.cariad.engineering", force_ssl=True),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=False),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
