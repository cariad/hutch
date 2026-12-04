from pickle import dumps, loads

from hutch.exceptions import StepFailed
from hutch.problem_slug import ProblemSlug


def test_message() -> None:
    """Test that `StepFailed` names the problem."""

    error = StepFailed(ProblemSlug.NO_DNS_ZONE)

    assert str(error) == "no-dns-zone"


def test_pickle() -> None:
    """Test that `StepFailed` survives pickling."""

    error = StepFailed(ProblemSlug.NO_DNS_ZONE)
    unpickled = loads(dumps(error))

    assert str(unpickled) == "no-dns-zone"
    assert unpickled.problem is ProblemSlug.NO_DNS_ZONE


def test_problem_is_public() -> None:
    """Test that `StepFailed` exposes its problem."""

    error = StepFailed(ProblemSlug.NO_DNS_ZONE)

    assert error.problem is ProblemSlug.NO_DNS_ZONE
