from collections.abc import Sequence

from hutch.domains import normalize_domain
from hutch.models import DnsRecord

from .cname_record_plan import CnameRecordPlan

CNAME = 2
"""bunny.net's type of a CNAME record."""

RECORD_TYPES = {
    0: "A",
    1: "AAAA",
    CNAME: "CNAME",
}
"""Names of the DNS record types that a CNAME record replaces, by bunny.net's type."""


def plan_cname_record(
    records: Sequence[DnsRecord],
    name: str,
    target: str | None,
) -> CnameRecordPlan:
    """
    Plan the changes that leave a name with only the CNAME record Hutch wants.

    The record Hutch wants is an enabled, unaccelerated CNAME record that points at the
    target. Any other A, AAAA, or CNAME record with the name would send visitors
    elsewhere, so it's removed. Records of other types are left alone.

    Args:
        records: Every record in the DNS zone.
        name: Record name, relative to the DNS zone's domain. Empty for the domain
            itself.
        target: Domain the CNAME record points at. `None` if it isn't known yet, in
            which case no record is the one Hutch wants.

    Returns:
        Plan.
    """

    name = normalize_domain(name)
    target = None if target is None else normalize_domain(target)

    found = False
    remove: list[DnsRecord] = []

    for record in sorted(records, key=lambda record: record.Id):
        if record.Type not in RECORD_TYPES:
            continue

        if normalize_domain(record.Name or "") != name:
            continue

        wanted = (
            target is not None
            and record.Type == CNAME
            and not record.Accelerated
            and not record.Disabled
            and normalize_domain(record.Value or "") == target
        )

        # Keep the first record Hutch wants, and remove any copies of it.
        if wanted and not found:
            found = True
        else:
            remove.append(record)

    return CnameRecordPlan(
        create=not found,
        remove=tuple(remove),
    )
