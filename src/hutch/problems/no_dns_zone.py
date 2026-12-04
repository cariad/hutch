from hutch.problem import Problem  # , make_problem_url
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def no_dns_zone(domain: str) -> Problem:
    """
    Make the problem of a domain not being in a bunny.net DNS zone.

    Args:
        domain: Domain.

    Returns:
        Problem.
    """

    return Problem(
        exit_code=ReturnCode.NO_DNS_ZONE,
        explanation=t"""
            Your bunny.net account doesn't have a DNS zone for {domain:domain}.
        """,
        resolution=t"""
            1. Follow bunny.net's DNS quickstart to import {domain:domain} into a DNS zone: https://bunny.net/docs/dns/quickstart
            2. Wait 48 hours for your updated domain records to propagate.
            3. Run hutch again.
        """,
        slug=ProblemSlug.NO_DNS_ZONE,
    )
