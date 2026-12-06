from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.models import PullZoneSettings
from tests.responses import make_pull_zone_settings


def test_update_pull_zone(
    bunny: Bunny,
    pull_zone_settings: PullZoneSettings,
    requests: FriendRequest,
) -> None:
    """Test that `update_pull_zone` posts the settings to the pull zone."""

    requests.expect.post(
        "/pullzone/456",
        json=make_pull_zone_settings(),
    )

    bunny.update_pull_zone(456, pull_zone_settings)
