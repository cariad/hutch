from collections.abc import Sequence
from functools import partial

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.dns_records import RECORD_TYPES, plan_cname_record
from hutch.domains import get_record_name
from hutch.hostnames import get_system_hostname
from hutch.models import DnsRecord, PullZone
from hutch.planned_change import PlannedChange
from hutch.resources import Resources
from hutch.website import Website


def _create_cname_record(
    bunny: Bunny,
    resources: Resources,
    *,
    dns_zone_id: int,
    name: str,
) -> None:
    """
    Point a name at a website's pull zone.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
        dns_zone_id: ID of the DNS zone that holds the website's records.
        name: Record name, relative to the DNS zone's domain.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.create_cname_record(
        dns_zone_id,
        name,
        get_system_hostname(resources.get_pull_zone()),
    )


def _delete_dns_record(
    bunny: Bunny,
    resources: Resources,
    *,
    dns_zone_id: int,
    record_id: int,
) -> None:
    """
    Delete a DNS record.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
        dns_zone_id: ID of the DNS zone that holds the record.
        record_id: ID of the record.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.delete_dns_record(dns_zone_id, record_id)


def plan_dns_records(
    website: Website,
    pull_zone: PullZone | None,
    records: Sequence[DnsRecord],
) -> list[PlannedChange]:
    """
    Plan the changes that point a website's domains at its pull zone, and nowhere else.

    The CNAME records must exist before the domains are added to the pull zone, so
    bunny.net can issue their certificates.

    Args:
        website: Website.
        pull_zone: The website's pull zone, if it has one.
        records: Every record in the website's DNS zone.

    Returns:
        Planned changes, in the order to make them.
    """

    changes: list[PlannedChange] = []
    target = get_system_hostname(pull_zone) if pull_zone else None

    for hostname in website.hostnames:
        name = get_record_name(hostname, website.dns_zone_domain)
        plan = plan_cname_record(records, name, target)

        for record in plan.remove:
            record_type = RECORD_TYPES[record.Type]
            value = f" {record.Value}" if record.Value else ""

            changes.append(
                PlannedChange(
                    apply=partial(
                        _delete_dns_record,
                        dns_zone_id=website.dns_zone_id,
                        record_id=record.Id,
                    ),
                    kind=Change.REMOVE,
                    text=(t"Remove {record_type} record{value} from {hostname:domain}"),
                ),
            )

        if plan.create:
            changes.append(
                PlannedChange(
                    apply=partial(
                        _create_cname_record,
                        dns_zone_id=website.dns_zone_id,
                        name=name,
                    ),
                    kind=Change.CREATE,
                    text=t"Point {hostname:domain} at the pull zone",
                ),
            )

    return changes
