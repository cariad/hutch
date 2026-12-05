from hutch.printing import COLOR, render
from hutch.problem_slug import ProblemSlug
from hutch.problems import no_dns_zone
from hutch.return_code import ReturnCode


def test_explanation() -> None:
    """Test that `no_dns_zone` explains the problem."""

    problem = no_dns_zone("cariad.engineering")

    expected = "Your bunny.net account doesn't have a DNS zone for cariad.engineering."

    assert render(problem.explanation) == expected


def test_resolution() -> None:
    """Test that `no_dns_zone` describes the resolution."""

    problem = no_dns_zone("cariad.engineering")

    expected = (
        "1. Follow bunny.net's DNS quickstart to import cariad.engineering into a "
        "DNS zone: https://bunny.net/docs/dns/quickstart\n"
        "2. Wait 48 hours for your updated domain records to propagate.\n"
        "3. Run hutch again."
    )

    assert render(problem.resolution) == expected


def test_return_code() -> None:
    """Test that `no_dns_zone` has the return code for a missing DNS zone."""

    problem = no_dns_zone("cariad.engineering")

    assert problem.exit_code == ReturnCode.NO_DNS_ZONE


def test_slug() -> None:
    """Test that `no_dns_zone` has the slug of its documentation page."""

    problem = no_dns_zone("cariad.engineering")

    assert problem.slug is ProblemSlug.NO_DNS_ZONE


def test_styles() -> None:
    """Test that `no_dns_zone` only uses styles that exist."""

    problem = no_dns_zone("cariad.engineering")

    render(problem.explanation, COLOR)
    render(problem.resolution, COLOR)
