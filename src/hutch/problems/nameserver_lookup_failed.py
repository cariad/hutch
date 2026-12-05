from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def nameserver_lookup_failed(domain: str, reason: str) -> Problem:
    """
    Make the problem of a domain's nameservers not being found in DNS.

    Args:
        domain: Domain.
        reason: Why the lookup failed.

    Returns:
        Problem.
    """

    return Problem(
        exit_code=ReturnCode.NAMESERVER_LOOKUP_FAILED,
        explanation=t"""
            hutch needs to check {domain:domain}'s nameservers, but couldn't look them up.

            {reason}
        """,
        resolution=t"""
            1. Check your internet connection.
            2. Run hutch again.
            3. If it still fails, ask your domain registrar to check {domain:domain}'s nameservers.
        """,
        slug=ProblemSlug.NAMESERVER_LOOKUP_FAILED,
    )
