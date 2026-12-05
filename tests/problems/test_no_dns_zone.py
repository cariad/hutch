from hutch.printing import render
from hutch.problems import no_dns_zone


def test_explanation() -> None:
    """Test that `no_dns_zone` explains the problem."""

    problem = no_dns_zone("cariad.engineering")

    expected = (
        "hutch needs to create DNS records for cariad.engineering, but your "
        "bunny.net account doesn't have a DNS zone for it."
    )

    assert render(problem.explanation) == expected


def test_resolution() -> None:
    """Test that `no_dns_zone` describes the resolution."""

    problem = no_dns_zone("cariad.engineering")

    expected = (
        "1. Follow bunny.net's DNS quickstart to create a DNS zone for "
        "cariad.engineering: https://bunny.net/docs/dns/quickstart\n"
        "2. Wait 48 hours for the change to take effect.\n"
        "3. Run hutch again."
    )

    assert render(problem.resolution) == expected
