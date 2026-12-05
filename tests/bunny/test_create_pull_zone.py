from datetime import datetime
from unittest.mock import patch

from friendrequest import FriendRequest

from hutch.bunny import Bunny
from tests.responses import expect_add_pull_zone


def test_create_pull_zone(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_pull_zone` creates a pull zone."""

    expect_add_pull_zone(
        requests,
        "cariadengineering-20261205123456",
    )

    with patch("hutch.bunny.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2026, 12, 5, 12, 34, 56)
        bunny.create_pull_zone("cariad.engineering", 123)


def test_create_pull_zone__name_taken(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_pull_zone` tries a new name."""

    expect_add_pull_zone(
        requests,
        "cariadengineering-20261205123456",
    ).with_response(
        json={
            "ErrorKey": "pullzone.name_taken",
        },
        status=400,
    )

    expect_add_pull_zone(
        requests,
        "cariadengineering-20261205123457",
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.sleep") as mock_sleep,
    ):
        mock_datetime.now.side_effect = [
            datetime(2026, 12, 5, 12, 34, 56),
            datetime(2026, 12, 5, 12, 34, 57),
        ]

        bunny.create_pull_zone("cariad.engineering", 123)

    mock_sleep.assert_called_once_with(1)
