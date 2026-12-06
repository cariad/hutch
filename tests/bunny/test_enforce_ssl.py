from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_enforce_ssl(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `enforce_ssl` enforces HTTPS on a normalised hostname."""

    requests.expect.post(
        "/pullzone/456/setForceSSL",
        json={
            "Hostname": "cariad.engineering",
            "ForceSSL": True,
        },
    )

    bunny.enforce_ssl(456, "Cariad.Engineering.")
