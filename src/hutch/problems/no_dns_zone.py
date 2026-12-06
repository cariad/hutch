from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def no_dns_zone(domain: str) -> Problem:
    """
    Make the problem of neither a domain nor any domain above it having a DNS zone.

    Args:
        domain: Domain.

    Returns:
        Problem.
    """

    return Problem(
        exit_code=ReturnCode.NO_DNS_ZONE,
        explanation=t"""
            Hutch needs to create DNS records for {domain:domain}, but your bunny.net account doesn't have a DNS zone for it or any domain above it.
        """,
        resolution=t"""
            1. Follow bunny.net's DNS quickstart to create a DNS zone for the domain you registered: https://bunny.net/docs/dns/quickstart
            2. Wait 48 hours for the change to take effect.
            3. Run Hutch again.
        """,
        slug=ProblemSlug.NO_DNS_ZONE,
    )
