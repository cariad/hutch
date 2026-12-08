from logging import DEBUG
from unittest.mock import Mock, call

from pytest import LogCaptureFixture

from hutch.change import Change
from hutch.models import PullZone, PullZoneSettings, StorageZone
from hutch.resources import Resources
from hutch.stages import plan_pull_zone
from hutch.website import Website
from tests.plans import apply_plan, describe_plan


def test_plan_pull_zone(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_pull_zone` plans nothing when the pull zone is right."""

    plan = plan_pull_zone(website, pull_zone, storage_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    assert described == []
    assert mock_bunny.method_calls == []


def test_plan_pull_zone__logs_wrong_settings(
    caplog: LogCaptureFixture,
    pull_zone: PullZone,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_pull_zone` logs the names of the settings it plans to update."""

    wrong_pull_zone = pull_zone.model_copy(
        update={
            "CacheErrorResponses": True,
            "RoutingFilters": None,
        },
    )

    caplog.set_level(DEBUG)

    plan_pull_zone(website, wrong_pull_zone, storage_zone)

    expected = [
        "Pull zone settings to update: CacheErrorResponses, RoutingFilters",
    ]

    assert caplog.messages == expected


def test_plan_pull_zone__no_pull_zone(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_pull_zone` plans a new pull zone with Hutch's settings."""

    resources.pull_zone = None

    plan = plan_pull_zone(website, None, storage_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Create a pull zone"),
    ]

    expected_calls = [
        call.create_pull_zone("cariad.engineering", pull_zone_settings),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
    assert resources.pull_zone == new_pull_zone
    assert resources.storage_zone == storage_zone


def test_plan_pull_zone__no_pull_zone_created_wrong(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """
    Test that `plan_pull_zone` plans to fix a new pull zone's wrong setting.

    bunny.net creates the pull zone with a setting Hutch doesn't want.
    """

    created_pull_zone = new_pull_zone.model_copy(
        update={
            "CacheErrorResponses": True,
        },
    )

    mock_bunny.create_pull_zone.return_value = created_pull_zone
    resources.pull_zone = None

    plan = plan_pull_zone(website, None, storage_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Create a pull zone"),
    ]

    expected_calls = [
        call.create_pull_zone("cariad.engineering", pull_zone_settings),
        call.update_pull_zone(456, pull_zone_settings),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
    assert resources.pull_zone == created_pull_zone


def test_plan_pull_zone__no_pull_zone_or_storage_zone(
    missing_resources: Resources,
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    pull_zone_settings: PullZoneSettings,
    website: Website,
) -> None:
    """
    Test that `plan_pull_zone` plans a new pull zone with a new origin.

    Its origin is the storage zone created before it.
    """

    created_pull_zone = new_pull_zone.model_copy(update={"StorageZoneId": 124})
    created_storage_zone = new_storage_zone.model_copy(update={"Id": 124})

    mock_bunny.create_pull_zone.return_value = created_pull_zone

    plan = plan_pull_zone(website, None, None)

    described = describe_plan(plan)

    missing_resources.storage_zone = created_storage_zone

    apply_plan(plan, mock_bunny, missing_resources)

    expected = [
        (Change.CREATE, "Create a pull zone"),
    ]

    expected_calls = [
        call.create_pull_zone(
            "cariad.engineering",
            pull_zone_settings.model_copy(update={"StorageZoneId": 124}),
        ),
    ]

    assert described == expected
    assert missing_resources.pull_zone == created_pull_zone
    assert mock_bunny.method_calls == expected_calls


def test_plan_pull_zone__no_storage_zone(
    mock_bunny: Mock,
    new_storage_zone: StorageZone,
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    resources: Resources,
    website: Website,
) -> None:
    """
    Test that `plan_pull_zone` plans to give a pull zone a new origin.

    The origin is the storage zone created before it.
    """

    created_storage_zone = new_storage_zone.model_copy(update={"Id": 124})

    plan = plan_pull_zone(website, pull_zone, None)

    described = describe_plan(plan)

    resources.storage_zone = created_storage_zone

    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.UPDATE, "Reset the pull zone's settings"),
    ]

    expected_calls = [
        call.update_pull_zone(
            456,
            pull_zone_settings.model_copy(update={"StorageZoneId": 124}),
        ),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
    assert resources.pull_zone == pull_zone


def test_plan_pull_zone__wrong_origin(
    mock_bunny: Mock,
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """
    Test that `plan_pull_zone` plans to replace a pull zone's origin.

    The pull zone's other origin is replaced with the storage zone.
    """

    other_storage_zone = storage_zone.model_copy(update={"Id": 124})

    resources.storage_zone = other_storage_zone

    plan = plan_pull_zone(website, pull_zone, other_storage_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.UPDATE, "Reset the pull zone's settings"),
    ]

    expected_calls = [
        call.update_pull_zone(
            456,
            pull_zone_settings.model_copy(update={"StorageZoneId": 124}),
        ),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_pull_zone__wrong_settings(
    mock_bunny: Mock,
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    resources: Resources,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_pull_zone` plans to reset a pull zone's wrong settings."""

    wrong_pull_zone = pull_zone.model_copy(
        update={
            "CacheErrorResponses": True,
            "RoutingFilters": None,
        },
    )

    resources.pull_zone = wrong_pull_zone

    plan = plan_pull_zone(website, wrong_pull_zone, storage_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.UPDATE, "Reset the pull zone's settings"),
    ]

    expected_calls = [
        call.update_pull_zone(456, pull_zone_settings),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
