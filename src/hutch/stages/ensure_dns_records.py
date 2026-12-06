from hutch.bunny import Bunny
from hutch.change import Change
from hutch.dns_records import RECORD_TYPES, plan_cname_record
from hutch.domains import get_record_name
from hutch.hostnames import get_system_hostname
from hutch.models import PullZone
from hutch.printing import COLOR
from hutch.step import step
from hutch.website import Website


def ensure_dns_records(
    bunny: Bunny,
    website: Website,
    pull_zone: PullZone,
    *,
    deploy: bool,
) -> None:
    """
    Make sure both of a website's domains point at its pull zone, and nowhere else.

    The CNAME records must exist before the domains are added to the pull zone, so
    bunny.net can issue their certificates.

    Args:
        bunny: bunny.net API client.
        website: Website.
        pull_zone: The website's pull zone.
        deploy: Whether to make changes. They're only previewed otherwise.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    color_dns_zone_domain = COLOR["domain"](website.dns_zone_domain)

    with step(f"Reading {color_dns_zone_domain}'s DNS records..."):
        records = bunny.get_dns_records(website.dns_zone_id)

    target = get_system_hostname(pull_zone)

    for hostname in website.hostnames:
        color_hostname = COLOR["domain"](hostname)
        name = get_record_name(hostname, website.dns_zone_domain)
        plan = plan_cname_record(records, name, target)

        for record in plan.remove:
            with step(
                f"Removing {RECORD_TYPES[record.Type]} record {record.Value} "
                f"from {color_hostname}...",
                deploy=deploy,
            ) as removing:
                if removing.should(Change.REMOVE):
                    bunny.delete_dns_record(website.dns_zone_id, record.Id)

        with step(
            f"Pointing {color_hostname} at pull zone...",
            deploy=deploy,
        ) as pointing:
            if plan.create and pointing.should(Change.CREATE):
                bunny.create_cname_record(website.dns_zone_id, name, target)
