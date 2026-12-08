from hutch.models import PullZone, PullZoneSettings
from hutch.opinions import find_wrong_pull_zone_settings


def test_find_wrong_pull_zone_settings(
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `find_wrong_pull_zone_settings` finds none when all are right."""

    wrong = find_wrong_pull_zone_settings(pull_zone, pull_zone_settings)

    assert wrong == ()


def test_find_wrong_pull_zone_settings__one(
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `find_wrong_pull_zone_settings` finds the one setting that differs."""

    pull_zone = pull_zone.model_copy(
        update={
            "StorageZoneId": 789,
        },
    )

    wrong = find_wrong_pull_zone_settings(pull_zone, pull_zone_settings)

    assert wrong == ("StorageZoneId",)


def test_find_wrong_pull_zone_settings__routing_filters_differ(
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `find_wrong_pull_zone_settings` finds different routing filters."""

    pull_zone = pull_zone.model_copy(
        update={
            "RoutingFilters": ["all", "eu"],
        },
    )

    wrong = find_wrong_pull_zone_settings(pull_zone, pull_zone_settings)

    assert wrong == ("RoutingFilters",)


def test_find_wrong_pull_zone_settings__routing_filters_none(
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `find_wrong_pull_zone_settings` finds missing routing filters."""

    pull_zone = pull_zone.model_copy(
        update={
            "RoutingFilters": None,
        },
    )

    wrong = find_wrong_pull_zone_settings(pull_zone, pull_zone_settings)

    assert wrong == ("RoutingFilters",)


def test_find_wrong_pull_zone_settings__routing_filters_none_or_empty(
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """
    Test that `find_wrong_pull_zone_settings` accepts no routing filters.

    No routing filters are treated as an empty list.
    """

    pull_zone = pull_zone.model_copy(
        update={
            "RoutingFilters": None,
        },
    )

    pull_zone_settings = pull_zone_settings.model_copy(
        update={
            "RoutingFilters": [],
        },
    )

    wrong = find_wrong_pull_zone_settings(pull_zone, pull_zone_settings)

    assert wrong == ()


def test_find_wrong_pull_zone_settings__routing_filters_order(
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `find_wrong_pull_zone_settings` ignores routing filters' order."""

    pull_zone = pull_zone.model_copy(
        update={
            "RoutingFilters": ["scrubbing", "eu", "all"],
        },
    )

    pull_zone_settings = pull_zone_settings.model_copy(
        update={
            "RoutingFilters": ["all", "eu", "scrubbing"],
        },
    )

    wrong = find_wrong_pull_zone_settings(pull_zone, pull_zone_settings)

    assert wrong == ()


def test_find_wrong_pull_zone_settings__several(
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
) -> None:
    """Test that `find_wrong_pull_zone_settings` finds several in alphabetical order."""

    pull_zone = pull_zone.model_copy(
        update={
            "CacheControlMaxAgeOverride": 600,
            "EnableGeoZoneUS": False,
            "RoutingFilters": ["eu"],
            "Type": 1,
            "UseStaleWhileOffline": None,
        },
    )

    wrong = find_wrong_pull_zone_settings(pull_zone, pull_zone_settings)

    expected = (
        "CacheControlMaxAgeOverride",
        "EnableGeoZoneUS",
        "RoutingFilters",
        "Type",
        "UseStaleWhileOffline",
    )

    assert wrong == expected
