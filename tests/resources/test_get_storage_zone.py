from pytest import raises

from hutch.models import StorageZone
from hutch.resources import Resources


def test_get_storage_zone(resources: Resources, storage_zone: StorageZone) -> None:
    """Test that `get_storage_zone` gives the website's storage zone."""

    actual = resources.get_storage_zone()

    assert actual == storage_zone


def test_get_storage_zone__no_storage_zone(missing_resources: Resources) -> None:
    """Test that `get_storage_zone` fails when the storage zone hasn't been created yet."""

    with raises(RuntimeError) as ex:
        missing_resources.get_storage_zone()

    assert str(ex.value) == "The storage zone hasn't been created yet"
