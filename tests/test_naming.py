from hutch.naming import make_unique


def test_make_unique() -> None:
    """Test that `make_unique` appends a suffix."""

    unique = make_unique("foo")
    assert unique == "foo-ea020206"
