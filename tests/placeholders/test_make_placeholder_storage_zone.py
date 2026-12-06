from hutch.models import StorageZone
from hutch.placeholders import make_placeholder_storage_zone


def test_make_placeholder_storage_zone() -> None:
    """Test that `make_placeholder_storage_zone` makes a storage zone with no 404 page."""

    storage_zone = make_placeholder_storage_zone()

    expected = StorageZone(
        Custom404FilePath=None,
        Id=0,
        Name="preview",
    )

    assert storage_zone == expected
