from unittest.mock import Mock, call

from ansiscape import bright_green, yellow
from pytest import CaptureFixture, mark, param

from hutch.models import StorageZone, UpdateStorageZone
from hutch.stages import ensure_storage_zone
from hutch.website import Website


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_ensure_storage_zone(
    capsys: CaptureFixture[str],
    deploy: bool,
    mock_bunny: Mock,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_storage_zone` changes nothing when the storage zone is right."""

    actual = ensure_storage_zone(
        mock_bunny,
        website,
        storage_zone,
        deploy=deploy,
    )

    captured = capsys.readouterr()

    expected = (
        f"Checking storage zone... {bright_green('OK')}\n"
        f"Checking storage zone's 404 page... {bright_green('OK')}\n"
    )

    assert actual == storage_zone
    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_storage_zone__deploy_404_page(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_storage_zone` sets the 404 page of a storage zone without Hutch's."""

    actual = ensure_storage_zone(
        mock_bunny,
        website,
        new_storage_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    expected_calls = [
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
    ]

    expected_err = (
        f"Checking storage zone... {bright_green('OK')}\n"
        f"Checking storage zone's 404 page... {bright_green('UPDATED')}\n"
    )

    assert actual == new_storage_zone
    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_storage_zone__deploy_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_storage_zone` creates a storage zone, then sets its 404 page."""

    actual = ensure_storage_zone(
        mock_bunny,
        website,
        None,
        deploy=True,
    )

    captured = capsys.readouterr()

    expected_calls = [
        call.create_storage_zone_for_domain("cariad.engineering"),
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
    ]

    expected_err = (
        f"Checking storage zone... {bright_green('CREATED')}\n"
        f"Checking storage zone's 404 page... {bright_green('UPDATED')}\n"
    )

    assert actual == new_storage_zone
    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_storage_zone__deploy_other_404_page(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_storage_zone` replaces a 404 page that isn't Hutch's."""

    other = storage_zone.model_copy(
        update={
            "Custom404FilePath": "/other.html",
        },
    )

    ensure_storage_zone(
        mock_bunny,
        website,
        other,
        deploy=True,
    )

    captured = capsys.readouterr()

    expected_calls = [
        call.update_storage_zone(
            123,
            UpdateStorageZone(Custom404FilePath="/404.html"),
        ),
    ]

    expected_err = (
        f"Checking storage zone... {bright_green('OK')}\n"
        f"Checking storage zone's 404 page... {bright_green('UPDATED')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_storage_zone__preview_404_page(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_storage_zone` previews setting the 404 page without setting it."""

    actual = ensure_storage_zone(
        mock_bunny,
        website,
        new_storage_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    expected = (
        f"Checking storage zone... {bright_green('OK')}\n"
        f"Checking storage zone's 404 page... {yellow('WOULD UPDATE')}\n"
    )

    assert actual == new_storage_zone
    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_storage_zone__preview_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    website: Website,
) -> None:
    """Test that `ensure_storage_zone` previews a new storage zone with a placeholder."""

    actual = ensure_storage_zone(
        mock_bunny,
        website,
        None,
        deploy=False,
    )

    captured = capsys.readouterr()

    expected_err = (
        f"Checking storage zone... {yellow('WOULD CREATE')}\n"
        f"Checking storage zone's 404 page... {yellow('WOULD UPDATE')}\n"
    )

    expected_storage_zone = StorageZone(
        Custom404FilePath=None,
        Id=0,
        Name="preview",
    )

    assert actual == expected_storage_zone
    assert captured.err == expected_err
    assert mock_bunny.method_calls == []


def test_ensure_storage_zone__preview_other_404_page(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `ensure_storage_zone` only previews replacing a 404 page that isn't Hutch's."""

    other = storage_zone.model_copy(
        update={
            "Custom404FilePath": "/other.html",
        },
    )

    ensure_storage_zone(
        mock_bunny,
        website,
        other,
        deploy=False,
    )

    captured = capsys.readouterr()

    expected = (
        f"Checking storage zone... {bright_green('OK')}\n"
        f"Checking storage zone's 404 page... {yellow('WOULD UPDATE')}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []
