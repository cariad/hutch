from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_add_pull_zone_hostname(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `add_pull_zone_hostname` adds a normalised hostname."""

    requests.expect.post(
        "/pullzone/456/addHostname",
        json={
            "Hostname": "cariad.engineering",
        },
    )

    bunny.add_pull_zone_hostname(456, "Cariad.Engineering.")
