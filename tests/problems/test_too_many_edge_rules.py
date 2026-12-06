from hutch.printing import render
from hutch.problems import too_many_edge_rules


def test_explanation() -> None:
    """Test that `too_many_edge_rules` explains the problem."""

    problem = too_many_edge_rules(51, 50)
    explanation = render(problem.explanation)

    expected = (
        "Hutch's configuration needs 51 edge rules, but a pull zone is allowed 50."
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `too_many_edge_rules` describes the resolution."""

    problem = too_many_edge_rules(51, 50)
    resolution = render(problem.resolution)

    expected = (
        "1. In hutch.json, remove content types, or extensions of immutable files. "
        "Each content type needs one edge rule, and each immutable extension needs "
        "two.\n"
        "2. If bunny.net's support has raised your limit on edge rules, set "
        "maximum_edge_rules in hutch.json to your new limit instead.\n"
        "3. Run Hutch again."
    )

    assert resolution == expected
