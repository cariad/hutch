from hutch.printing import render
from hutch.problems import domains_in_different_pull_zones


def test_explanation() -> None:
    """Test that `domains_in_different_pull_zones` explains the problem."""

    problem = domains_in_different_pull_zones(
        "cariad.engineering",
        "www.cariad.engineering",
    )

    expected = (
        "Hutch needs cariad.engineering and www.cariad.engineering to be hostnames "
        "of the same pull zone, but they're hostnames of different pull zones."
    )

    assert render(problem.explanation) == expected


def test_resolution() -> None:
    """Test that `domains_in_different_pull_zones` describes the resolution."""

    problem = domains_in_different_pull_zones(
        "cariad.engineering",
        "www.cariad.engineering",
    )

    expected = (
        "1. In the bunny.net dashboard, find the two pull zones and choose the one "
        "to keep.\n"
        "2. Remove the hostname from the other pull zone.\n"
        "3. Run Hutch again."
    )

    assert render(problem.resolution) == expected
