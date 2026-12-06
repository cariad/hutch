from friendrequest import FriendRequest
from pytest import mark, param

from hutch.bunny import Bunny


@mark.parametrize(
    "force_ssl",
    [
        param(False, id="false"),
        param(True, id="true"),
    ],
)
def test_set_force_ssl(
    bunny: Bunny,
    force_ssl: bool,
    requests: FriendRequest,
) -> None:
    """Test that `set_force_ssl` sets Force SSL on a normalised hostname."""

    requests.expect.post(
        "/pullzone/456/setForceSSL",
        json={
            "ForceSSL": force_ssl,
            "Hostname": "cariad.engineering",
        },
    )

    bunny.set_force_ssl(456, "Cariad.Engineering.", force_ssl=force_ssl)
