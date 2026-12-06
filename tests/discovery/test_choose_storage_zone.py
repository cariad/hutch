from pytest import mark, param

from hutch.discovery import choose_storage_zone
from hutch.models import PullZone, StorageZone
from hutch.website import Website


def test_choose_storage_zone(
    new_storage_zone: StorageZone,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_storage_zone` chooses the origin of the website's pull zone."""

    origin = new_storage_zone.model_copy(update={"Name": "origin"})
    unfinished = new_storage_zone.model_copy(update={"Id": 789})

    chosen = choose_storage_zone(
        pull_zone,
        [pull_zone],
        [unfinished, origin],
        website,
    )

    assert chosen is origin


def test_choose_storage_zone__linked_not_adopted(
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `choose_storage_zone` leaves a storage zone that is any pull zone's origin."""

    other = new_pull_zone.model_copy(update={"Name": "example"})

    chosen = choose_storage_zone(
        None,
        [other],
        [new_storage_zone],
        website,
    )

    assert chosen is None


def test_choose_storage_zone__missing_origin(
    new_storage_zone: StorageZone,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_storage_zone` adopts an unfinished one when the origin is missing."""

    unfinished = new_storage_zone.model_copy(update={"Id": 789})

    chosen = choose_storage_zone(
        pull_zone,
        [pull_zone],
        [unfinished],
        website,
    )

    assert chosen is unfinished


def test_choose_storage_zone__newest(
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `choose_storage_zone` chooses the newest of several unfinished ones."""

    newest = new_storage_zone.model_copy(update={"Id": 789})
    oldest = new_storage_zone.model_copy(update={"Id": 100})

    chosen = choose_storage_zone(
        None,
        [],
        [new_storage_zone, newest, oldest],
        website,
    )

    assert chosen is newest


def test_choose_storage_zone__none(website: Website) -> None:
    """Test that `choose_storage_zone` chooses nothing when there are no storage zones."""

    chosen = choose_storage_zone(None, [], [], website)

    assert chosen is None


@mark.parametrize(
    "name",
    [
        param("blog-cariad-engineering-20261205123456", id="subdomain"),
        param("cariad-engineering", id="no timestamp"),
        param("cariad-engineering-2026120512345", id="short timestamp"),
        param("cariad-engineering-20261205123456-copy", id="suffix"),
        param("cariad-engineering-blog-20261205123456", id="longer domain"),
        param(None, id="no name"),
    ],
)
def test_choose_storage_zone__similar_name_not_adopted(
    name: str | None,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `choose_storage_zone` leaves storage zones named for other websites."""

    other = new_storage_zone.model_copy(update={"Name": name})

    chosen = choose_storage_zone(None, [], [other], website)

    assert chosen is None


@mark.parametrize(
    "name",
    [
        param("cariad-engineering-20261205123456", id="domain"),
        param("www-cariad-engineering-20261205123456", id="redirecting domain"),
    ],
)
def test_choose_storage_zone__unfinished(
    name: str,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `choose_storage_zone` adopts an unfinished storage zone for either domain."""

    unfinished = new_storage_zone.model_copy(update={"Name": name})

    chosen = choose_storage_zone(None, [], [unfinished], website)

    assert chosen is unfinished
