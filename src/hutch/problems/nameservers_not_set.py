from collections.abc import Sequence

from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def nameservers_not_set(
    domain: str,
    expected: Sequence[str],
    live: Sequence[str],
) -> Problem:
    """
    Make the problem of a domain not using its bunny.net DNS zone's nameservers.

    Args:
        domain: Domain.
        expected: Nameservers of the domain's bunny.net DNS zone.
        live: Nameservers the domain uses now. Empty if it has none.

    Returns:
        Problem.
    """

    if live:
        explanation = t"""
            hutch needs {domain:domain} to use the nameservers {expected:good}, but it uses {live:bad}.
        """

    else:
        explanation = t"""
            hutch needs {domain:domain} to use the nameservers {expected:good}, but it doesn't have any.
        """

    return Problem(
        exit_code=ReturnCode.NAMESERVERS_NOT_SET,
        explanation=explanation,
        resolution=t"""
            1. At your domain registrar, set {domain:domain}'s nameservers to {expected:good}.
            2. Wait 48 hours for the change to take effect.
            3. Run hutch again.
        """,
        slug=ProblemSlug.NAMESERVERS_NOT_SET,
    )
