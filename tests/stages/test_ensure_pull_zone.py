from logging import DEBUG
from unittest.mock import Mock, call

from ansiscape import bright_green, yellow
from pytest import CaptureFixture, LogCaptureFixture, mark, param

from hutch.models import PullZone, PullZoneSettings, StorageZone
from hutch.stages import ensure_pull_zone
from hutch.website import Website


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_ensure_pull_zone(
    capsys: CaptureFixture[str],
    deploy: bool,
    mock_bunny: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_pull_zone` changes nothing when the pull zone is right."""

    actual = ensure_pull_zone(
        mock_bunny,
        website,
        pull_zone,
        storage_zone,
        deploy=deploy,
    )

    captured = capsys.readouterr()

    expected = (
        f"Checking pull zone... {bright_green('OK')}\n"
        f"Checking pull zone settings... {bright_green('OK')}\n"
    )

    assert actual == pull_zone
    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_pull_zone__deploy_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_pull_zone` creates a pull zone with the settings Hutch wants."""

    actual = ensure_pull_zone(
        mock_bunny,
        website,
        None,
        storage_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    expected_calls = [
        call.create_pull_zone("cariad.engineering", pull_zone_settings),
    ]

    expected_err = (
        f"Checking pull zone... {bright_green('CREATED')}\n"
        f"Checking pull zone settings... {bright_green('OK')}\n"
    )

    assert actual == new_pull_zone
    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_pull_zone__deploy_wrong_origin(
    mock_bunny: Mock,
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_pull_zone` makes the storage zone the origin of a pull zone with another."""

    other_storage_zone = storage_zone.model_copy(update={"Id": 124})

    ensure_pull_zone(
        mock_bunny,
        website,
        pull_zone,
        other_storage_zone,
        deploy=True,
    )

    expected = [
        call.update_pull_zone(
            456,
            pull_zone_settings.model_copy(update={"StorageZoneId": 124}),
        ),
    ]

    assert mock_bunny.method_calls == expected


def test_ensure_pull_zone__deploy_wrong_settings(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    pull_zone_settings: PullZoneSettings,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_pull_zone` updates a pull zone whose settings aren't what Hutch wants."""

    wrong_pull_zone = pull_zone.model_copy(
        update={
            "CacheErrorResponses": True,
            "RoutingFilters": None,
        },
    )

    actual = ensure_pull_zone(
        mock_bunny,
        website,
        wrong_pull_zone,
        storage_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    expected_calls = [
        call.update_pull_zone(456, pull_zone_settings),
    ]

    expected_err = (
        f"Checking pull zone... {bright_green('OK')}\n"
        f"Checking pull zone settings... {bright_green('UPDATED')}\n"
    )

    assert actual == wrong_pull_zone
    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_pull_zone__logs_wrong_settings(
    caplog: LogCaptureFixture,
    mock_bunny: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_pull_zone` logs the names of the settings it updates."""

    wrong_pull_zone = pull_zone.model_copy(
        update={
            "CacheErrorResponses": True,
            "RoutingFilters": None,
        },
    )

    caplog.set_level(DEBUG)

    ensure_pull_zone(
        mock_bunny,
        website,
        wrong_pull_zone,
        storage_zone,
        deploy=True,
    )

    expected = [
        "Pull zone settings to update: CacheErrorResponses, RoutingFilters",
    ]

    assert caplog.messages == expected


def test_ensure_pull_zone__preview_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone_settings: PullZoneSettings,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_pull_zone` previews a new pull zone with a placeholder."""

    actual = ensure_pull_zone(
        mock_bunny,
        website,
        None,
        storage_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    expected_err = (
        f"Checking pull zone... {yellow('WOULD CREATE')}\n"
        f"Checking pull zone settings... {bright_green('OK')}\n"
    )

    expected_pull_zone = PullZone(
        **pull_zone_settings.model_dump(),
        EdgeRules=[],
        Hostnames=[],
        Id=0,
        Name="preview",
    )

    assert actual == expected_pull_zone
    assert captured.err == expected_err
    assert mock_bunny.method_calls == []


def test_ensure_pull_zone__preview_wrong_settings(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_pull_zone` previews updating settings without updating them."""

    wrong_pull_zone = pull_zone.model_copy(update={"CacheErrorResponses": True})

    actual = ensure_pull_zone(
        mock_bunny,
        website,
        wrong_pull_zone,
        storage_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    expected = (
        f"Checking pull zone... {bright_green('OK')}\n"
        f"Checking pull zone settings... {yellow('WOULD UPDATE')}\n"
    )

    assert actual == wrong_pull_zone
    assert captured.err == expected
    assert mock_bunny.method_calls == []
