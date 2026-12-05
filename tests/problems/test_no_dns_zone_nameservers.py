from hutch.printing import COLOR, render
from hutch.problem_slug import ProblemSlug
from hutch.problems import no_dns_zone_nameservers
from hutch.return_code import ReturnCode


def test_explanation() -> None:
    """Test that `no_dns_zone_nameservers` explains the problem."""

    problem = no_dns_zone_nameservers("cariad.engineering")

    explanation = render(problem.explanation)

    expected = (
        "hutch needs to know the nameservers of cariad.engineering's bunny.net DNS "
        "zone, but bunny.net didn't give them."
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `no_dns_zone_nameservers` describes the resolution."""

    problem = no_dns_zone_nameservers("cariad.engineering")

    resolution = render(problem.resolution)

    expected = (
        "1. Run hutch again.\n"
        "2. If it still fails, ask bunny.net support to check cariad.engineering's "
        "DNS zone."
    )

    assert resolution == expected


def test_return_code() -> None:
    """Test that `no_dns_zone_nameservers` has the return code for missing nameservers."""

    problem = no_dns_zone_nameservers("cariad.engineering")

    assert problem.exit_code == ReturnCode.NO_DNS_ZONE_NAMESERVERS


def test_slug() -> None:
    """Test that `no_dns_zone_nameservers` has the slug of its documentation page."""

    problem = no_dns_zone_nameservers("cariad.engineering")

    assert problem.slug is ProblemSlug.NO_DNS_ZONE_NAMESERVERS


def test_styles() -> None:
    """Test that `no_dns_zone_nameservers` only uses styles that exist."""

    problem = no_dns_zone_nameservers("cariad.engineering")

    render(problem.explanation, COLOR)
    render(problem.resolution, COLOR)
