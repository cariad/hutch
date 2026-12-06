from datetime import datetime
from unittest.mock import call, patch

from friendrequest import FriendRequest
from pytest import raises

from hutch.bunny import Bunny
from hutch.exceptions import BunnyError
from hutch.models import PullZone, PullZoneSettings
from tests.responses import expect_add_pull_zone, expect_pull_zone_page, make_pull_zone


def test_create_pull_zone(
    bunny: Bunny,
    pull_zone_settings: PullZoneSettings,
    requests: FriendRequest,
) -> None:
    """Test that `create_pull_zone` creates a pull zone."""

    expect_add_pull_zone(
        requests,
        "cariad-engineering-20261205123456",
    )

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="cariad-engineering-20261205123456.b-cdn.net",
                hostname_id=10,
                name="cariad-engineering-20261205123456",
                pull_zone_id=456,
            ),
        ],
        search="cariad-engineering-20261205123456",
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.sleep") as mock_sleep,
    ):
        mock_datetime.now.return_value = datetime(2026, 12, 5, 12, 34, 56)
        pull_zone = bunny.create_pull_zone("cariad.engineering", pull_zone_settings)

    expected = PullZone.model_validate(
        make_pull_zone(
            hostname="cariad-engineering-20261205123456.b-cdn.net",
            hostname_id=10,
            name="cariad-engineering-20261205123456",
            pull_zone_id=456,
        ),
    )

    assert pull_zone == expected

    mock_sleep.assert_not_called()


def test_create_pull_zone__found_after_retries(
    bunny: Bunny,
    pull_zone_settings: PullZoneSettings,
    requests: FriendRequest,
) -> None:
    """Test that `create_pull_zone` keeps looking for the new pull zone."""

    expect_add_pull_zone(
        requests,
        "cariad-engineering-20261205123456",
    )

    expect_pull_zone_page(
        requests,
        1,
        [],
        search="cariad-engineering-20261205123456",
    )

    expect_pull_zone_page(
        requests,
        1,
        [],
        search="cariad-engineering-20261205123456",
    )

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="cariad-engineering-20261205123456.b-cdn.net",
                hostname_id=10,
                name="cariad-engineering-20261205123456",
                pull_zone_id=456,
            ),
        ],
        search="cariad-engineering-20261205123456",
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.sleep") as mock_sleep,
    ):
        mock_datetime.now.return_value = datetime(2026, 12, 5, 12, 34, 56)
        pull_zone = bunny.create_pull_zone("cariad.engineering", pull_zone_settings)

    expected = PullZone.model_validate(
        make_pull_zone(
            hostname="cariad-engineering-20261205123456.b-cdn.net",
            hostname_id=10,
            name="cariad-engineering-20261205123456",
            pull_zone_id=456,
        ),
    )

    expected_sleeps = [
        call(1),
        call(1),
    ]

    assert mock_sleep.call_args_list == expected_sleeps
    assert pull_zone == expected


def test_create_pull_zone__name_taken(
    bunny: Bunny,
    pull_zone_settings: PullZoneSettings,
    requests: FriendRequest,
) -> None:
    """Test that `create_pull_zone` tries a new name."""

    expect_add_pull_zone(
        requests,
        "cariad-engineering-20261205123456",
    ).with_response(
        json={
            "ErrorKey": "pullzone.name_taken",
        },
        status=400,
    )

    expect_add_pull_zone(
        requests,
        "cariad-engineering-20261205123457",
    )

    expect_pull_zone_page(
        requests,
        1,
        [
            make_pull_zone(
                hostname="cariad-engineering-20261205123457.b-cdn.net",
                hostname_id=10,
                name="cariad-engineering-20261205123457",
                pull_zone_id=456,
            ),
        ],
        search="cariad-engineering-20261205123457",
    )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.sleep") as mock_sleep,
    ):
        mock_datetime.now.side_effect = [
            datetime(2026, 12, 5, 12, 34, 56),
            datetime(2026, 12, 5, 12, 34, 57),
        ]

        pull_zone = bunny.create_pull_zone("cariad.engineering", pull_zone_settings)

    expected = PullZone.model_validate(
        make_pull_zone(
            hostname="cariad-engineering-20261205123457.b-cdn.net",
            hostname_id=10,
            name="cariad-engineering-20261205123457",
            pull_zone_id=456,
        ),
    )

    assert pull_zone == expected

    mock_sleep.assert_called_once_with(1)


def test_create_pull_zone__not_found(
    bunny: Bunny,
    pull_zone_settings: PullZoneSettings,
    requests: FriendRequest,
) -> None:
    """Test that `create_pull_zone` raises if it can't find the new pull zone."""

    expect_add_pull_zone(
        requests,
        "cariad-engineering-20261205123456",
    )

    # The first check, then 30 retries.
    for _ in range(31):
        expect_pull_zone_page(
            requests,
            1,
            [],
            search="cariad-engineering-20261205123456",
        )

    with (
        patch("hutch.bunny.datetime") as mock_datetime,
        patch("hutch.bunny.sleep") as mock_sleep,
        raises(BunnyError) as ex,
    ):
        mock_datetime.now.return_value = datetime(2026, 12, 5, 12, 34, 56)
        bunny.create_pull_zone("cariad.engineering", pull_zone_settings)

    expected_message = (
        "Created pull zone cariad-engineering-20261205123456, but bunny.net still "
        "didn't know about it after 30 seconds. This is probably a temporary "
        "bunny.net issue, so please try again later."
    )

    expected_sleeps = [call(1)] * 30

    assert ex.value.response is None
    assert mock_sleep.call_args_list == expected_sleeps
    assert str(ex.value) == expected_message
