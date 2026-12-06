from unittest.mock import Mock, call

from hutch.change import Change
from hutch.models import StorageZone, UpdateStorageZone
from hutch.resources import Resources
from hutch.stages import plan_storage_zone
from hutch.website import Website
from tests.plans import apply_plan, describe_plan


def test_plan_storage_zone(
    mock_bunny: Mock,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_storage_zone` plans nothing when the storage zone is right."""

    plan = plan_storage_zone(website, storage_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    assert described == []
    assert mock_bunny.method_calls == []


def test_plan_storage_zone__no_404_page(
    mock_bunny: Mock,
    new_storage_zone: StorageZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_storage_zone` plans the 404 page of a storage zone without one."""

    resources.storage_zone = new_storage_zone

    plan = plan_storage_zone(website, new_storage_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.UPDATE, "Serve /404.html when a file is missing"),
    ]

    expected_calls = [
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
    assert resources.storage_zone == new_storage_zone


def test_plan_storage_zone__no_storage_zone(
    missing_resources: Resources,
    mock_bunny: Mock,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_storage_zone` plans a new storage zone that sets its own 404 page."""

    plan = plan_storage_zone(website, None)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, missing_resources)

    expected = [
        (Change.CREATE, "Create a storage zone"),
    ]

    expected_calls = [
        call.create_storage_zone_for_domain("cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
    ]

    assert described == expected
    assert missing_resources.pull_zone is None
    assert missing_resources.storage_zone == new_storage_zone
    assert mock_bunny.method_calls == expected_calls


def test_plan_storage_zone__other_404_page(
    mock_bunny: Mock,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_storage_zone` plans to replace a 404 page that isn't Hutch's."""

    other = storage_zone.model_copy(
        update={
            "Custom404FilePath": "/other.html",
        },
    )

    resources.storage_zone = other

    plan = plan_storage_zone(website, other)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.UPDATE, "Serve /404.html when a file is missing"),
    ]

    expected_calls = [
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
