from datetime import datetime
from unittest.mock import patch

from friendrequest import FriendRequest
from pytest import raises

from hutch.bunny import Bunny
from hutch.exceptions import BunnyError
from hutch.models import StorageZone
from tests.responses import expect_add_storage_zone


def test_create_storage_zone_for_domain(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_storage_zone_for_domain` creates a storage zone."""

    expect_add_storage_zone(
        requests,
        "cariadengineering-20261205123456",
    ).with_response(
        json={
            "Id": 123,
            "Name": "cariadengineering-20261205123456",
        },
    )

    requests.expect.post(
        "/storagezone/123",
        json={
            "Custom404FilePath": "/404.html",
        },
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.requests", requests),
    ):
        mock_datetime.now.return_value = datetime(2026, 12, 5, 12, 34, 56)
        storage_zone = bunny.create_storage_zone_for_domain("cariad.engineering")

    expected = StorageZone(
        Id=123,
        Name="cariadengineering-20261205123456",
    )

    assert storage_zone == expected

    requests.assert_all_called()


def test_create_storage_zone_for_domain__name_taken(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_storage_zone_for_domain` tries a new name."""

    expect_add_storage_zone(
        requests,
        "cariadengineering-20261205123456",
    ).with_response(
        json={
            "ErrorKey": "storagezone.name_taken",
        },
        status=400,
    )

    expect_add_storage_zone(
        requests,
        "cariadengineering-20261205123457",
    ).with_response(
        json={
            "Id": 123,
            "Name": "cariadengineering-20261205123457",
        },
    )

    requests.expect.post(
        "/storagezone/123",
        json={
            "Custom404FilePath": "/404.html",
        },
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.requests", requests),
        patch("hutch.bunny.sleep") as mock_sleep,
    ):
        mock_datetime.now.side_effect = [
            datetime(2026, 12, 5, 12, 34, 56),
            datetime(2026, 12, 5, 12, 34, 57),
        ]

        storage_zone = bunny.create_storage_zone_for_domain("cariad.engineering")

    expected = StorageZone(
        Id=123,
        Name="cariadengineering-20261205123457",
    )

    assert storage_zone == expected

    mock_sleep.assert_called_once_with(1)
    requests.assert_all_called()


def test_create_storage_zone_for_domain__raises(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_storage_zone_for_domain` raises `BunnyError`."""

    expect_add_storage_zone(
        requests,
        "cariadengineering-20261205123456",
    ).with_response(
        json={
            "ErrorKey": "storagezone.foo",
        },
        status=400,
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.requests", requests),
        raises(BunnyError) as ex,
    ):
        mock_datetime.now.return_value = datetime(2026, 12, 5, 12, 34, 56)
        bunny.create_storage_zone_for_domain("cariad.engineering")

    response = ex.value.response

    assert response is not None
    assert response.status_code == 400

    requests.assert_all_called()


def test_create_storage_zone_for_domain__raises_without_json(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_storage_zone_for_domain` raises without a JSON body."""

    expect_add_storage_zone(
        requests,
        "cariadengineering-20261205123456",
    ).with_response(
        status=500,
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.requests", requests),
        raises(BunnyError) as ex,
    ):
        mock_datetime.now.return_value = datetime(2026, 12, 5, 12, 34, 56)
        bunny.create_storage_zone_for_domain("cariad.engineering")

    response = ex.value.response

    assert response is not None
    assert response.status_code == 500

    requests.assert_all_called()
