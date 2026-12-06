from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def domains_in_different_pull_zones(
    domain: str,
    redirecting_domain: str,
) -> Problem:
    """
    Make the problem of a website's two domains being hostnames of different pull zones.

    Args:
        domain: Domain of the website.
        redirecting_domain: Domain that redirects to the website's domain.

    Returns:
        Problem.
    """

    return Problem(
        exit_code=ReturnCode.DOMAINS_IN_DIFFERENT_PULL_ZONES,
        explanation=t"""
            Hutch needs {domain:domain} and {redirecting_domain:domain} to be hostnames of the same pull zone, but they're hostnames of different pull zones.
        """,
        resolution=t"""
            1. In the bunny.net dashboard, find the two pull zones and choose the one to keep.
            2. Remove the hostname from the other pull zone.
            3. Run Hutch again.
        """,
        slug=ProblemSlug.DOMAINS_IN_DIFFERENT_PULL_ZONES,
    )
