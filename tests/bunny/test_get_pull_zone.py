from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.models import PullZone
from tests.responses import make_pull_zone


def test_get_pull_zone(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_pull_zone` gets a pull zone by its ID."""

    body = make_pull_zone(
        hostname="cariad-engineering-20261205123456.b-cdn.net",
        hostname_id=10,
        name="cariad-engineering-20261205123456",
        pull_zone_id=456,
    )

    requests.expect.get("/pullzone/456").with_response(json=body)

    pull_zone = bunny.get_pull_zone(456)

    expected = PullZone.model_validate(body)

    assert pull_zone == expected
