import logging

from dns.exception import DNSException

from hutch.bunny import Bunny
from hutch.domains import get_nameservers, sort_domains
from hutch.exceptions import StepFailed
from hutch.printing import COLOR
from hutch.problems import (
    nameserver_lookup_failed,
    nameservers_not_set,
    no_dns_zone,
    no_dns_zone_nameservers,
)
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
            raise StepFailed(no_dns_zone(request.domain))

        if not dns_zone.Nameserver1 or not dns_zone.Nameserver2:
            raise StepFailed(no_dns_zone_nameservers(request.domain))

    with step("Checking nameservers..."):
        try:
            live_nameservers = get_nameservers(request.domain)

        except DNSException as ex:
            problem = nameserver_lookup_failed(request.domain, str(ex))
            raise StepFailed(problem) from ex

        expect_nameservers = sort_domains(dns_zone.Nameserver1, dns_zone.Nameserver2)

        if live_nameservers != expect_nameservers:
            problem = nameservers_not_set(
                domain=request.domain,
                expected=expect_nameservers,
                live=live_nameservers,
            )

            raise StepFailed(problem)

    logger.info(
        "TODO: Perform '%s' on '%s'.",
        request.verb,
        request.domain,
    )

    return ReturnCode.SUCCESS
