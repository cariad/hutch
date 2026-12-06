import logging

from ansiscape import yellow
from dns.exception import DNSException
from pydantic import ValidationError

from hutch.bunny import Bunny
from hutch.configuration import load_config
from hutch.domains import (
    get_nameservers,
    get_possible_dns_zones,
    get_record_name,
    get_redirecting_domain,
    normalize_domain,
    sort_domains,
)
from hutch.exceptions import StepFailed
from hutch.models import DnsZone, StorageZone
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


def _get_closest_dns_zone(bunny: Bunny, domain: str) -> tuple[str, DnsZone]:
    """
    Get the DNS zone that holds a domain's records.

    That's the closest DNS zone of the domain and the domains above it, so a DNS
    zone for `blog.example.com` wins over one for `example.com`.

    Args:
        bunny: bunny.net API client.
        domain: Domain name.

    Returns:
        Domain of the DNS zone, and the DNS zone.

    Raises:
        StepFailed: None of the domains has a DNS zone.
    """

    for dns_zone_domain in get_possible_dns_zones(domain):
        if dns_zone := bunny.get_dns_zone_by_domain(dns_zone_domain):
            return dns_zone_domain, dns_zone

    raise StepFailed(no_dns_zone(domain))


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

    # Steps that change something don't when previewing.
    change_ok = None if deploy else "NO (PREVIEW)"

    domain = normalize_domain(request.domain)
    color_domain = COLOR["domain"](domain)

    with step("Reading configuration..."):
        try:
            configuration = load_config()

        except (OSError, ValidationError) as ex:
            raise StepFailed(invalid_configuration(ex)) from ex

    with step(f"Finding {color_domain}'s DNS zone..."):
        dns_zone_domain, dns_zone = _get_closest_dns_zone(bunny, domain)

        if not dns_zone.Nameserver1 or not dns_zone.Nameserver2:
            raise StepFailed(no_dns_zone_nameservers(dns_zone_domain))

    color_dns_zone_domain = COLOR["domain"](dns_zone_domain)

    redirecting_domain = get_redirecting_domain(domain, dns_zone_domain)
    color_redirecting_domain = COLOR["domain"](redirecting_domain)

    with step(f"Checking {color_dns_zone_domain}'s nameservers..."):
        try:
            live_nameservers = get_nameservers(dns_zone_domain)

        except DNSException as ex:
            problem = nameserver_lookup_failed(dns_zone_domain, str(ex))
            raise StepFailed(problem) from ex

        expect_nameservers = sort_domains(dns_zone.Nameserver1, dns_zone.Nameserver2)

        if live_nameservers != expect_nameservers:
            problem = nameservers_not_set(
                domain=dns_zone_domain,
                expected=expect_nameservers,
                live=live_nameservers,
            )

            raise StepFailed(problem)

    with step("Checking pull zone..."):
        pull_zone = bunny.get_pull_zone_by_domain(domain)

    if pull_zone is None:
        storage_zone: StorageZone | None = None

        with step("Creating storage zone...", ok=change_ok):
            if deploy:
                storage_zone = bunny.create_storage_zone_for_domain(domain)

        with step("Creating pull zone...", ok=change_ok):
            if deploy and storage_zone:
                pull_zone = bunny.create_pull_zone(domain, storage_zone.Id)

        # The CNAME records must exist before the hostnames are added to the pull zone,
        # so bunny.net can issue the hostnames' certificates.
        with step("Creating CNAME records...", ok=change_ok):
            if deploy and pull_zone:
                target = f"{pull_zone.Name}.b-cdn.net"

                for hostname in (domain, redirecting_domain):
                    name = get_record_name(hostname, dns_zone_domain)
                    bunny.create_cname_record(dns_zone.Id, name, target)

        for hostname in (domain, redirecting_domain):
            with step(
                f"Adding {COLOR['domain'](hostname)} to pull zone...",
                ok=change_ok,
            ):
                if deploy and pull_zone:
                    bunny.add_pull_zone_hostname(pull_zone.Id, hostname)

            with step(
                f"Requesting certificate for {COLOR['domain'](hostname)}...",
                ok=change_ok,
            ):
                if deploy and pull_zone:
                    bunny.load_free_certificate(hostname)

        with step(
            f"Enforcing HTTPS on {color_domain}...",
            ok=change_ok,
        ):
            if deploy and pull_zone:
                bunny.enforce_ssl(pull_zone.Id, domain)

        with step(
            f"Redirecting {color_redirecting_domain} to {color_domain}...",
            ok=change_ok,
        ):
            if deploy and pull_zone:
                bunny.redirect_hostname(
                    pull_zone.Id,
                    redirecting_domain,
                    domain,
                    except_acme_challenges=True,
                )

        with step(
            f"Redirecting b-cdn.net hostname to {color_domain}...",
            ok=change_ok,
        ):
            if deploy and pull_zone:
                bunny.redirect_hostname(
                    pull_zone.Id,
                    f"{pull_zone.Name}.b-cdn.net",
                    domain,
                )

        for extension, content_type in configuration.get_content_types().items():
            with step(
                f"Serving {yellow(f'.{extension}')} files as {yellow(content_type)}...",
                ok=change_ok,
            ):
                if deploy and pull_zone:
                    bunny.set_content_type(pull_zone.Id, extension, content_type)

        for extension in configuration.get_immutable():
            with step(
                f"Making {yellow(f'.{extension}')} files immutable...",
                ok=change_ok,
            ):
                if deploy and pull_zone:
                    bunny.cache_for_one_year(pull_zone.Id, extension)

    logger.info(
        "TODO: Perform '%s' on '%s'.",
        request.verb,
        request.domain,
    )

    return ReturnCode.SUCCESS
