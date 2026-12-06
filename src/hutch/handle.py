from dns.exception import DNSException
from pydantic import ValidationError

from hutch.bunny import Bunny
from hutch.configuration import load_config
from hutch.domains import (
    get_nameservers,
    get_possible_dns_zones,
    get_redirecting_domain,
    normalize_domain,
    sort_domains,
)
from hutch.exceptions import StepFailed
from hutch.models import DnsZone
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
from hutch.stages import (
    ensure_dns_records,
    ensure_edge_rules,
    ensure_hostnames,
    ensure_pull_zone,
    ensure_storage_zone,
    find_pull_zone_and_storage_zone,
)
from hutch.step import step
from hutch.verb import Verb
from hutch.website import Website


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

    website = Website(
        dns_zone_domain=dns_zone_domain,
        dns_zone_id=dns_zone.Id,
        domain=domain,
        redirecting_domain=get_redirecting_domain(domain, dns_zone_domain),
    )

    pull_zone, storage_zone = find_pull_zone_and_storage_zone(bunny, website)

    storage_zone = ensure_storage_zone(
        bunny,
        website,
        storage_zone,
        deploy=deploy,
    )

    pull_zone = ensure_pull_zone(
        bunny,
        website,
        pull_zone,
        storage_zone,
        deploy=deploy,
    )

    ensure_dns_records(
        bunny,
        website,
        pull_zone,
        deploy=deploy,
    )

    ensure_hostnames(
        bunny,
        website,
        pull_zone,
        deploy=deploy,
    )

    ensure_edge_rules(
        bunny,
        configuration,
        website,
        pull_zone,
        deploy=deploy,
    )

    return ReturnCode.SUCCESS
