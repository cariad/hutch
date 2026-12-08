from hutch.configuration import Configuration


def test_get_content_types() -> None:
    """Test that `get_content_types` gives Hutch's default content types."""

    configuration = Configuration()
    content_types = configuration.get_content_types()

    expected = {
        "webmanifest": "application/manifest+json",
    }

    assert content_types == expected


def test_get_content_types__added() -> None:
    """Test that `get_content_types` adds configured content types, in order."""

    configuration = Configuration(
        content_types={
            "ttf": "font/ttf",
            "mjs": "text/javascript",
        },
    )

    content_types = list(configuration.get_content_types().items())

    expected = [
        ("mjs", "text/javascript"),
        ("ttf", "font/ttf"),
        ("webmanifest", "application/manifest+json"),
    ]

    assert content_types == expected


def test_get_content_types__overridden() -> None:
    """Test that `get_content_types` lets configured content types win."""

    configuration = Configuration(
        content_types={
            "webmanifest": "application/json",
        },
    )

    content_types = configuration.get_content_types()

    expected = {
        "webmanifest": "application/json",
    }

    assert content_types == expected
