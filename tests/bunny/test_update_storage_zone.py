from friendrequest import FriendRequest
from pytest import mark, param

from hutch.bunny import Bunny
from hutch.models import UpdateStorageZone


@mark.parametrize(
    "custom_404_file_path",
    [
        param(None, id="null"),
        param("/404.html", id="path"),
    ],
)
def test_update_storage_zone(
    bunny: Bunny,
    custom_404_file_path: str | None,
    requests: FriendRequest,
) -> None:
    """Test that `update_storage_zone` posts the changes to the storage zone."""

    requests.expect.post(
        "/storagezone/123",
        json={
            "Custom404FilePath": custom_404_file_path,
        },
    )

    storage_zone = UpdateStorageZone(Custom404FilePath=custom_404_file_path)

    bunny.update_storage_zone(123, storage_zone)
