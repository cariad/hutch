from hutch.printing import COLOR, render
from hutch.problem_slug import ProblemSlug
from hutch.problems import nameserver_lookup_failed
from hutch.return_code import ReturnCode


def test_explanation() -> None:
    """Test that `nameserver_lookup_failed` explains the problem."""

    problem = nameserver_lookup_failed(
        "cariad.engineering",
        "The DNS operation timed out.",
    )

    explanation = render(problem.explanation)

    expected = (
        "hutch needs to check cariad.engineering's nameservers, but couldn't look "
        "them up.\n"
        "\n"
        "The DNS operation timed out."
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `nameserver_lookup_failed` describes the resolution."""

    problem = nameserver_lookup_failed(
        "cariad.engineering",
        "The DNS operation timed out.",
    )

    resolution = render(problem.resolution)

    expected = (
        "1. Check your internet connection.\n"
        "2. Run hutch again.\n"
        "3. If it still fails, ask your domain registrar to check "
        "cariad.engineering's nameservers."
    )

    assert resolution == expected


def test_return_code() -> None:
    """Test that `nameserver_lookup_failed` has the return code for a failed lookup."""

    problem = nameserver_lookup_failed(
        "cariad.engineering",
        "The DNS operation timed out.",
    )

    assert problem.exit_code == ReturnCode.NAMESERVER_LOOKUP_FAILED


def test_slug() -> None:
    """Test that `nameserver_lookup_failed` has the slug of its documentation page."""

    problem = nameserver_lookup_failed(
        "cariad.engineering",
        "The DNS operation timed out.",
    )

    assert problem.slug is ProblemSlug.NAMESERVER_LOOKUP_FAILED


def test_styles() -> None:
    """Test that `nameserver_lookup_failed` only uses styles that exist."""

    problem = nameserver_lookup_failed(
        "cariad.engineering",
        "The DNS operation timed out.",
    )

    render(problem.explanation, COLOR)
    render(problem.resolution, COLOR)
