from unittest.mock import Mock

from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.models import StorageZone
from tests.responses import make_storage_zone


def test_list_storage_zones(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `list_storage_zones` lists every storage zone."""

    requests.expect.get("/storagezone").with_response(
        json=[
            make_storage_zone(123, "cariad-engineering-20261205123456", "/404.html"),
            make_storage_zone(124, "notcariad-engineering-20261205123456"),
        ],
    )

    storage_zones = bunny.list_storage_zones()

    expected = [
        StorageZone(
            Custom404FilePath="/404.html",
            Id=123,
            Name="cariad-engineering-20261205123456",
        ),
        StorageZone(
            Custom404FilePath=None,
            Id=124,
            Name="notcariad-engineering-20261205123456",
        ),
    ]

    assert storage_zones == expected


def test_list_storage_zones__none(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `list_storage_zones` lists nothing from an empty list."""

    requests.expect.get("/storagezone").with_response(json=[])

    storage_zones = bunny.list_storage_zones()

    assert storage_zones == []


def test_list_storage_zones__timeout(
    bunny: Bunny,
    mock_request: Mock,
) -> None:
    """Test that `list_storage_zones` waits 30 seconds for a response."""

    mock_request.return_value.json.return_value = []

    bunny.list_storage_zones()

    assert mock_request.call_args.kwargs["timeout"] == 30
