from unittest.mock import Mock, call

from ansiscape import bright_green
from pytest import CaptureFixture, raises

from hutch.exceptions import StepFailed
from hutch.models import PullZone, StorageZone
from hutch.problem_slug import ProblemSlug
from hutch.stages import find_pull_zone_and_storage_zone
from hutch.website import Website
from tests.models import make_hostname


def test_find_pull_zone_and_storage_zone(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    pull_zone: PullZone,
    storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` gets the website's pull zone afresh, with its origin."""

    # The listed pull zone is out of date: it has the hostnames but nothing else.
    listed = new_pull_zone.model_copy(update={"Hostnames": pull_zone.Hostnames})

    mock_bunny.get_pull_zone.return_value = pull_zone
    mock_bunny.list_pull_zones.return_value = [listed]
    mock_bunny.list_storage_zones.return_value = [storage_zone]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)
    captured = capsys.readouterr()

    expected_calls = [
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
    ]

    expected_err = (
        f"Finding pull zone... {bright_green('OK')}\n"
        f"Finding storage zone... {bright_green('OK')}\n"
    )

    assert actual == (pull_zone, storage_zone)
    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_find_pull_zone_and_storage_zone__different_pull_zones(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` fails when the domains are hostnames of different pull zones."""

    mock_bunny.list_pull_zones.return_value = [
        new_pull_zone.model_copy(
            update={
                "Hostnames": [make_hostname(20, "cariad.engineering")],
                "Id": 456,
            },
        ),
        new_pull_zone.model_copy(
            update={
                "Hostnames": [make_hostname(30, "www.cariad.engineering")],
                "Id": 457,
            },
        ),
    ]

    with raises(StepFailed) as ex:
        find_pull_zone_and_storage_zone(mock_bunny, website)

    expected = [
        call.list_pull_zones(),
    ]

    assert ex.value.problem.slug is ProblemSlug.DOMAINS_IN_DIFFERENT_PULL_ZONES
    assert mock_bunny.method_calls == expected


def test_find_pull_zone_and_storage_zone__newest_unfinished_pull_zone(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` chooses the newest pull zone of unfinished deployments."""

    newest = new_pull_zone.model_copy(
        update={
            "Id": 457,
            "Name": "cariad-engineering-20261206123456",
        },
    )

    mock_bunny.get_pull_zone.return_value = newest
    mock_bunny.list_pull_zones.return_value = [new_pull_zone, newest]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    expected = [
        call.list_pull_zones(),
        call.get_pull_zone(457),
        call.list_storage_zones(),
    ]

    assert actual == (newest, None)
    assert mock_bunny.method_calls == expected


def test_find_pull_zone_and_storage_zone__newest_unfinished_storage_zone(
    mock_bunny: Mock,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` chooses the newest storage zone of unfinished deployments."""

    newest = new_storage_zone.model_copy(
        update={
            "Id": 124,
            "Name": "cariad-engineering-20261206123456",
        },
    )

    mock_bunny.list_storage_zones.return_value = [new_storage_zone, newest]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    assert actual == (None, newest)


def test_find_pull_zone_and_storage_zone__nothing(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` finds nothing in an empty bunny.net account."""

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)
    captured = capsys.readouterr()

    expected_calls = [
        call.list_pull_zones(),
        call.list_storage_zones(),
    ]

    expected_err = (
        f"Finding pull zone... {bright_green('OK')}\n"
        f"Finding storage zone... {bright_green('OK')}\n"
    )

    assert actual == (None, None)
    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_find_pull_zone_and_storage_zone__origin_not_listed(
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` finds no storage zone when the pull zone's origin is gone."""

    mock_bunny.get_pull_zone.return_value = pull_zone
    mock_bunny.list_pull_zones.return_value = [pull_zone]

    mock_bunny.list_storage_zones.return_value = [
        StorageZone(
            Custom404FilePath=None,
            Id=124,
            Name="other",
        ),
    ]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    assert actual == (pull_zone, None)


def test_find_pull_zone_and_storage_zone__origin_with_any_name(
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` finds the pull zone's origin whatever its name."""

    origin = StorageZone(
        Custom404FilePath=None,
        Id=123,
        Name="hand-made",
    )

    mock_bunny.get_pull_zone.return_value = pull_zone
    mock_bunny.list_pull_zones.return_value = [pull_zone]

    mock_bunny.list_storage_zones.return_value = [
        StorageZone(
            Custom404FilePath=None,
            Id=124,
            Name="cariad-engineering-20261206123456",
        ),
        origin,
    ]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    assert actual == (pull_zone, origin)


def test_find_pull_zone_and_storage_zone__other_websites(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` ignores other websites' pull zones and storage zones."""

    mock_bunny.list_pull_zones.return_value = [
        new_pull_zone.model_copy(
            update={
                "Hostnames": [make_hostname(40, "example.com")],
                "Id": 457,
                "StorageZoneId": 124,
            },
        ),
        new_pull_zone.model_copy(
            update={
                "Id": 458,
                "Name": "example-com-20261205123456",
                "StorageZoneId": 125,
            },
        ),
        new_pull_zone.model_copy(
            update={
                "Id": 459,
                "Name": None,
                "StorageZoneId": 126,
            },
        ),
    ]

    mock_bunny.list_storage_zones.return_value = [
        new_storage_zone.model_copy(update={"Id": 124}),
        new_storage_zone.model_copy(
            update={
                "Id": 127,
                "Name": "example-com-20261205123456",
            },
        ),
        new_storage_zone.model_copy(
            update={
                "Id": 128,
                "Name": None,
            },
        ),
    ]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    expected = [
        call.list_pull_zones(),
        call.list_storage_zones(),
    ]

    assert actual == (None, None)
    assert mock_bunny.method_calls == expected


def test_find_pull_zone_and_storage_zone__redirecting_domain(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` finds a pull zone by the redirecting domain in any letter case."""

    serving = new_pull_zone.model_copy(
        update={
            "Hostnames": [make_hostname(30, "WWW.Cariad.Engineering")],
            "Name": "hand-made",
        },
    )

    mock_bunny.get_pull_zone.return_value = serving
    mock_bunny.list_pull_zones.return_value = [serving]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    assert actual == (serving, None)


def test_find_pull_zone_and_storage_zone__serving_before_unfinished(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` chooses the pull zone with the hostnames over a newer unfinished one."""

    unfinished = new_pull_zone.model_copy(
        update={
            "Id": 457,
            "Name": "cariad-engineering-20261206123456",
        },
    )

    mock_bunny.get_pull_zone.return_value = pull_zone
    mock_bunny.list_pull_zones.return_value = [pull_zone, unfinished]

    find_pull_zone_and_storage_zone(mock_bunny, website)

    expected = [
        call(456),
    ]

    assert mock_bunny.get_pull_zone.call_args_list == expected


def test_find_pull_zone_and_storage_zone__unfinished(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` finds what an unfinished deployment created."""

    mock_bunny.get_pull_zone.return_value = new_pull_zone
    mock_bunny.list_pull_zones.return_value = [new_pull_zone]
    mock_bunny.list_storage_zones.return_value = [new_storage_zone]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    expected = [
        call.list_pull_zones(),
        call.get_pull_zone(456),
        call.list_storage_zones(),
    ]

    assert actual == (new_pull_zone, new_storage_zone)
    assert mock_bunny.method_calls == expected


def test_find_pull_zone_and_storage_zone__unfinished_for_redirecting_domain(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website_www: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` finds what was created for the redirecting domain."""

    mock_bunny.get_pull_zone.return_value = new_pull_zone
    mock_bunny.list_pull_zones.return_value = [new_pull_zone]
    mock_bunny.list_storage_zones.return_value = [new_storage_zone]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website_www)

    assert actual == (new_pull_zone, new_storage_zone)


def test_find_pull_zone_and_storage_zone__unfinished_pull_zone_without_hostnames(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` finds an unfinished pull zone that lists no hostnames."""

    unfinished = new_pull_zone.model_copy(update={"Hostnames": None})

    mock_bunny.get_pull_zone.return_value = unfinished
    mock_bunny.list_pull_zones.return_value = [unfinished]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    assert actual == (unfinished, None)


def test_find_pull_zone_and_storage_zone__unique_name_with_other_hostname(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `find_pull_zone_and_storage_zone` ignores a pull zone that serves another website, and its origin."""

    mock_bunny.list_pull_zones.return_value = [
        new_pull_zone.model_copy(
            update={
                "Hostnames": [
                    *(new_pull_zone.Hostnames or []),
                    make_hostname(40, "example.com"),
                ],
            },
        ),
    ]

    mock_bunny.list_storage_zones.return_value = [new_storage_zone]

    actual = find_pull_zone_and_storage_zone(mock_bunny, website)

    expected = [
        call.list_pull_zones(),
        call.list_storage_zones(),
    ]

    assert actual == (None, None)
    assert mock_bunny.method_calls == expected
