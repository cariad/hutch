from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def no_dns_zone_nameservers(domain: str) -> Problem:
    """
    Make the problem of bunny.net not giving a DNS zone's nameservers.

    Args:
        domain: Domain.

    Returns:
        Problem.
    """

    return Problem(
        exit_code=ReturnCode.NO_DNS_ZONE_NAMESERVERS,
        explanation=t"""
            hutch needs to know the nameservers of {domain:domain}'s bunny.net DNS zone, but bunny.net didn't give them.
        """,
        resolution=t"""
            1. Run hutch again.
            2. If it still fails, ask bunny.net support to check {domain:domain}'s DNS zone.
        """,
        slug=ProblemSlug.NO_DNS_ZONE_NAMESERVERS,
    )
