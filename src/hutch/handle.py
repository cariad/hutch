import logging

from hutch.bunny import Bunny
from hutch.exceptions import StepFailed
from hutch.printing import COLOR
from hutch.problem_slug import ProblemSlug
from hutch.request import Request
from hutch.return_code import ReturnCode
from hutch.step import step

logger = logging.getLogger(__name__)


def handle(
    bunny: Bunny,
    request: Request,
) -> ReturnCode:
    """
    Handle a request to take an action on a website.

    Args:
        bunny: bunny.net API client.
        request: Request.

    Returns:
        Shell return code.
    """

    color_domain = COLOR["domain"](request.domain)

    with step(f"Checking {color_domain} has a DNS zone..."):
        dns_zone = bunny.get_dns_zone_by_domain(request.domain)

        if dns_zone is None:
            raise StepFailed(ProblemSlug.NO_DNS_ZONE)

    logger.info(
        "TODO: Perform '%s' on '%s'.",
        request.verb,
        request.domain,
    )

    return ReturnCode.SUCCESS
