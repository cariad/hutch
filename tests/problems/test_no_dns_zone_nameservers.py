from hutch.printing import render
from hutch.problems import no_dns_zone_nameservers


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
