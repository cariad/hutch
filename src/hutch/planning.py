from collections.abc import Sequence

from hutch.configuration import Configuration
from hutch.models import DnsRecord, PullZone, StorageZone
from hutch.planned_change import PlannedChange
from hutch.stages import (
    plan_dns_records,
    plan_edge_rules,
    plan_hostnames,
    plan_pull_zone,
    plan_storage_zone,
)
from hutch.website import Website


def make_plan(
    configuration: Configuration,
    website: Website,
    pull_zone: PullZone | None,
    storage_zone: StorageZone | None,
    records: Sequence[DnsRecord],
) -> tuple[PlannedChange, ...]:
    """
    Plan every change that makes a website what Hutch wants it to be.

    Planning reads and changes nothing in bunny.net. The plan is made only from what's
    passed in.

    Args:
        configuration: Hutch's configuration.
        website: Website.
        pull_zone: The website's pull zone, if it has one.
        storage_zone: The website's storage zone, if it has one.
        records: Every record in the website's DNS zone.

    Returns:
        Planned changes, in the order to make them. Empty if the website is already what
        Hutch wants it to be.
    """

    return (
        *plan_storage_zone(website, storage_zone),
        *plan_pull_zone(website, pull_zone, storage_zone),
        *plan_dns_records(website, pull_zone, records),
        *plan_hostnames(website, pull_zone),
        *plan_edge_rules(configuration, website, pull_zone),
    )
