from hutch.configuration import Configuration


def test_get_mutable() -> None:
    """Test that `get_mutable` gives Hutch's default extensions."""

    configuration = Configuration()
    extensions = configuration.get_mutable()

    expected = [
        "html",
        "ico",
        "xml",
    ]

    assert extensions == expected


def test_get_mutable__empty() -> None:
    """Test that `get_mutable` gives nothing, not the defaults, for an empty list."""

    configuration = Configuration(mutable=set())
    extensions = configuration.get_mutable()

    assert extensions == []


def test_get_mutable__overridden() -> None:
    """Test that `get_mutable` gives configured extensions, not defaults, in order."""

    configuration = Configuration(
        mutable={
            "txt",
            "html",
        },
    )

    extensions = configuration.get_mutable()

    expected = [
        "html",
        "txt",
    ]

    assert extensions == expected
