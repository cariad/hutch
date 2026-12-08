from hutch.configuration import Configuration


def test_default_maximum_edge_rules() -> None:
    """Test that a pull zone is allowed bunny.net's default limit of 50 edge rules."""

    configuration = Configuration()

    assert configuration.maximum_edge_rules == 50
