import logging

from ansiscape import yellow
from dns.exception import DNSException
from pydantic import ValidationError

from hutch.bunny import Bunny
from hutch.configuration import load_config
from hutch.domains import get_nameservers, sort_domains
from hutch.exceptions import StepFailed
from hutch.models import StorageZone
from hutch.printing import COLOR
from hutch.problems import (
    invalid_configuration,
    nameserver_lookup_failed,
    nameservers_not_set,
    no_dns_zone,
    no_dns_zone_nameservers,
)
from hutch.request import Request
from hutch.return_code import ReturnCode
from hutch.step import step
from hutch.verb import Verb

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

    deploy = request.verb == Verb.DEPLOY

    www_domain = f"www.{request.domain}"

    color_domain = COLOR["domain"](request.domain)
    color_www_domain = COLOR["domain"](www_domain)

    with step("Reading configuration..."):
        try:
            configuration = load_config()

        except (OSError, ValidationError) as ex:
            raise StepFailed(invalid_configuration(ex)) from ex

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

    with step("Checking pull zone..."):
        pull_zone = bunny.get_pull_zone_by_domain(request.domain)

    if pull_zone is None:
        storage_zone: StorageZone | None = None

        with step("Creating storage zone...", ok=None if deploy else "NO (PREVIEW)"):
            if deploy:
                storage_zone = bunny.create_storage_zone_for_domain(request.domain)

        with step("Creating pull zone...", ok=None if deploy else "NO (PREVIEW)"):
            if deploy and storage_zone:
                pull_zone = bunny.create_pull_zone(request.domain, storage_zone.Id)

        # The CNAME records must exist before the hostnames are added to the pull zone,
        # so bunny.net can issue the hostnames' certificates.
        with step("Creating CNAME records...", ok=None if deploy else "NO (PREVIEW)"):
            if deploy and pull_zone:
                target = f"{pull_zone.Name}.b-cdn.net"

                bunny.create_cname_record(dns_zone.Id, "", target)
                bunny.create_cname_record(dns_zone.Id, "www", target)

        for hostname in (request.domain, www_domain):
            with step(
                f"Adding {COLOR['domain'](hostname)} to pull zone...",
                ok=None if deploy else "NO (PREVIEW)",
            ):
                if deploy and pull_zone:
                    bunny.add_pull_zone_hostname(pull_zone.Id, hostname)

            with step(
                f"Requesting certificate for {COLOR['domain'](hostname)}...",
                ok=None if deploy else "NO (PREVIEW)",
            ):
                if deploy and pull_zone:
                    bunny.load_free_certificate(hostname)

        with step(
            f"Enforcing HTTPS on {color_domain}...",
            ok=None if deploy else "NO (PREVIEW)",
        ):
            if deploy and pull_zone:
                bunny.enforce_ssl(pull_zone.Id, request.domain)

        with step(
            f"Redirecting {color_www_domain} to {color_domain}...",
            ok=None if deploy else "NO (PREVIEW)",
        ):
            if deploy and pull_zone:
                bunny.redirect_hostname(
                    pull_zone.Id,
                    www_domain,
                    request.domain,
                    except_acme_challenges=True,
                )

        with step(
            f"Redirecting b-cdn.net hostname to {color_domain}...",
            ok=None if deploy else "NO (PREVIEW)",
        ):
            if deploy and pull_zone:
                bunny.redirect_hostname(
                    pull_zone.Id,
                    f"{pull_zone.Name}.b-cdn.net",
                    request.domain,
                )

        for extension, content_type in configuration.get_content_types().items():
            with step(
                f"Serving {yellow(f'.{extension}')} files as {yellow(content_type)}...",
                ok=None if deploy else "NO (PREVIEW)",
            ):
                if deploy and pull_zone:
                    bunny.set_content_type(pull_zone.Id, extension, content_type)

        for extension in configuration.get_immutable():
            with step(
                f"Making {yellow(f'.{extension}')} files immutable...",
                ok=None if deploy else "NO (PREVIEW)",
            ):
                if deploy and pull_zone:
                    bunny.cache_for_one_year(pull_zone.Id, extension)

    logger.info(
        "TODO: Perform '%s' on '%s'.",
        request.verb,
        request.domain,
    )

    return ReturnCode.SUCCESS
