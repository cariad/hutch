from pathlib import Path

from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def too_many_edge_rules(
    count: int,
    maximum: int,
    configuration_path: Path,
) -> Problem:
    """
    Make the problem of a configuration needing more edge rules than its maximum.

    Args:
        count: Number of edge rules the configuration needs.
        maximum: The most edge rules a pull zone is allowed.
        configuration_path: Path to the configuration file.

    Returns:
        Problem.
    """

    path = str(configuration_path)

    return Problem(
        exit_code=ReturnCode.TOO_MANY_EDGE_RULES,
        explanation=t"""
            Hutch's configuration needs {count:bad} edge rules, but a pull zone is allowed {maximum:good}.
        """,
        resolution=t"""
            1. In {path:bad}, remove content types, or extensions of immutable files. Each content type needs one edge rule, and each immutable extension needs two.
            2. If bunny.net's support has raised your limit on edge rules, set maximum_edge_rules in {path:bad} to your new limit instead.
            3. Run Hutch again.
        """,
        slug=ProblemSlug.TOO_MANY_EDGE_RULES,
    )
