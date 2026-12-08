from hutch.configuration import Configuration


def test_get_immutable() -> None:
    """Test that `get_immutable` gives Hutch's default extensions."""

    configuration = Configuration()
    extensions = configuration.get_immutable()

    assert extensions == [
        "css",
        "webp",
        "woff2",
    ]


def test_get_immutable__empty() -> None:
    """Test that `get_immutable` gives nothing, not the defaults, for an empty list."""

    configuration = Configuration(immutable=set())
    extensions = configuration.get_immutable()

    assert extensions == []


def test_get_immutable__overridden() -> None:
    """Test that `get_immutable` gives configured extensions, not defaults, in order."""

    configuration = Configuration(
        immutable={
            "svg",
            "avif",
        },
    )

    extensions = configuration.get_immutable()

    expected = [
        "avif",
        "svg",
    ]

    assert extensions == expected
