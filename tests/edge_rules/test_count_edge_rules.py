from hutch.configuration import Configuration
from hutch.edge_rules import count_edge_rules


def test_count_edge_rules() -> None:
    """Test that `count_edge_rules` counts the edge rules of Hutch's defaults."""

    configuration = Configuration()
    count = count_edge_rules(configuration)

    assert count == 9


def test_count_edge_rules__configured() -> None:
    """Test that `count_edge_rules` counts one edge rule per content type and two per immutable extension."""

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

    count = count_edge_rules(configuration)

    assert count == 12
