from hutch.configuration import Configuration


def test_count_edge_rules() -> None:
    """Test that `count_edge_rules` counts the edge rules of Hutch's defaults."""

    configuration = Configuration()
    count = configuration.count_edge_rules()

    assert count == 9


def test_count_edge_rules__configured() -> None:
    """Test that `count_edge_rules` counts one per content type, two per extension."""

    configuration = Configuration(
        content_types={
            "mjs": "text/javascript",
            "webmanifest": "application/json",
        },
        immutable={
            "css",
            "svg",
        },
    )

    count = configuration.count_edge_rules()

    assert count == 8


def test_count_edge_rules__no_immutable() -> None:
    """Test that `count_edge_rules` counts none for an empty immutable list."""

    configuration = Configuration(immutable=set())
    count = configuration.count_edge_rules()

    assert count == 3
