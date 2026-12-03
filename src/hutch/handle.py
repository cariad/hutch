import logging

from hutch.client import Client
from hutch.request import Request
from hutch.return_code import ReturnCode

logger = logging.getLogger(__name__)


def handle(request: Request) -> ReturnCode:
    """
    Handle a request to take an action on a website.

    Args:
        request: Request.

    Returns:
        Shell return code.
    """

    logger.info(
        "TODO: Perform '%s' on '%s'.",
        request.verb,
        request.domain,
    )

    _bunny = Client()
    return ReturnCode.SUCCESS
