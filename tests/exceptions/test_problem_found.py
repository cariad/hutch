from pickle import dumps, loads

from hutch.exceptions import ProblemFound
from hutch.printing import render
from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug


def test_message(problem: Problem) -> None:
    """Test that `ProblemFound` names the problem."""

    error = ProblemFound(problem)

    assert str(error) == "no-dns-zone"


def test_pickle(problem: Problem) -> None:
    """Test that `ProblemFound` survives pickling."""

    error = ProblemFound(problem)
    unpickled = loads(dumps(error))

    explanation = render(unpickled.problem.explanation)
    resolution = render(unpickled.problem.resolution)

    assert str(unpickled) == "no-dns-zone"
    assert unpickled.problem.exit_code == problem.exit_code
    assert explanation == "cariad.engineering has a problem."
    assert resolution == "Fix cariad.engineering."
    assert unpickled.problem.slug is ProblemSlug.NO_DNS_ZONE


def test_problem_is_public(problem: Problem) -> None:
    """Test that `ProblemFound` exposes its problem."""

    error = ProblemFound(problem)

    assert error.problem is problem
