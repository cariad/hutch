from pytest import mark

from hutch.problem_slug import ProblemSlug
from hutch.problems import PROBLEMS
from hutch.request import Request


@mark.parametrize("slug", ProblemSlug)
def test_problems(request_preview: Request, slug: ProblemSlug) -> None:
    """Test that `PROBLEMS` makes the problem for every slug."""

    problem = PROBLEMS[slug](request_preview)

    assert problem.slug is slug
