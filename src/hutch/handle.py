import sys

from dns.exception import DNSException
from pydantic import ValidationError

from hutch.bunny import Bunny
from hutch.configuration import load_config
from hutch.confirmation import confirm
from hutch.domains import (
    get_nameservers,
    get_possible_dns_zones,
    get_redirecting_domain,
    normalize_domain,
    sort_domains,
)
from hutch.edge_rules import count_edge_rules
from hutch.exceptions import BunnyError, ProblemFound
from hutch.models import DnsZone
from hutch.planning import make_plan
from hutch.printing import COLOR, render
from hutch.problems import (
    invalid_configuration,
    nameserver_lookup_failed,
    nameservers_not_set,
    no_dns_zone,
    no_dns_zone_nameservers,
    too_many_edge_rules,
)
from hutch.reporting import print_failure, print_plan, print_progress
from hutch.resources import Resources
from hutch.return_code import ReturnCode
from hutch.stages import find_pull_zone_and_storage_zone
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
        ProblemFound: None of the domains has a DNS zone.
    """

    for dns_zone_domain in get_possible_dns_zones(domain):
        if dns_zone := bunny.get_dns_zone_by_domain(dns_zone_domain):
            return dns_zone_domain, dns_zone

    raise ProblemFound(no_dns_zone(domain))


def handle(
    bunny: Bunny,
    domain: str,
) -> ReturnCode:
    """
    Plan a website's deployment, then deploy it if the user confirms the plan.

    Everything is read from bunny.net before the plan is made, and nothing is
    changed until the user confirms it. A website that needs no changes isn't
    asked about.

    Args:
        bunny: bunny.net API client.
        domain: The website's domain.

    Returns:
        Shell return code.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected before
            any change was made.
        ProblemFound: A problem prevents the website from being deployed.
    """

    domain = normalize_domain(domain)

    try:
        configuration = load_config()

    except (OSError, ValidationError) as ex:
        raise ProblemFound(invalid_configuration(ex)) from ex

    edge_rules = count_edge_rules(configuration)
    maximum_edge_rules = configuration.maximum_edge_rules

    if edge_rules > maximum_edge_rules:
        raise ProblemFound(too_many_edge_rules(edge_rules, maximum_edge_rules))

    dns_zone_domain, dns_zone = _get_closest_dns_zone(bunny, domain)

    if not dns_zone.Nameserver1 or not dns_zone.Nameserver2:
        raise ProblemFound(no_dns_zone_nameservers(dns_zone_domain))

    try:
        live_nameservers = get_nameservers(dns_zone_domain)

    except DNSException as ex:
        problem = nameserver_lookup_failed(dns_zone_domain, str(ex))
        raise ProblemFound(problem) from ex

    expect_nameservers = sort_domains(dns_zone.Nameserver1, dns_zone.Nameserver2)

    if live_nameservers != expect_nameservers:
        problem = nameservers_not_set(
            domain=dns_zone_domain,
            expected=expect_nameservers,
            live=live_nameservers,
        )

        raise ProblemFound(problem)

    website = Website(
        dns_zone_domain=dns_zone_domain,
        dns_zone_id=dns_zone.Id,
        domain=domain,
        redirecting_domain=get_redirecting_domain(domain, dns_zone_domain),
    )

    pull_zone, storage_zone = find_pull_zone_and_storage_zone(bunny, website)
    records = bunny.get_dns_records(website.dns_zone_id)

    plan = make_plan(configuration, website, pull_zone, storage_zone, records)

    if not plan:
        print(render(t"{domain:domain} is up to date.", COLOR))
        return ReturnCode.SUCCESS

    print_plan(domain, plan)

    if not confirm():
        print("Nothing was changed.", file=sys.stderr)
        return ReturnCode.NOT_CONFIRMED

    resources = Resources(
        pull_zone=pull_zone,
        storage_zone=storage_zone,
    )

    for index, change in enumerate(plan):
        print_progress(index + 1, len(plan), change)

        try:
            change.apply(bunny, resources)

        except BunnyError as ex:
            print_failure(plan[:index], change, str(ex))
            return ReturnCode.UNHANDLED_ERROR

        except KeyboardInterrupt:
            print_failure(plan[:index], change, "You interrupted it.")
            return ReturnCode.UNHANDLED_ERROR

    print(render(t"{domain:domain} is deployed.", COLOR))
    return ReturnCode.SUCCESS
