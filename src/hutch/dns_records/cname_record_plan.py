from dataclasses import dataclass

from hutch.models import DnsRecord


@dataclass(frozen=True)
class CnameRecordPlan:
    """What to change so that a name has only the CNAME record Hutch wants."""

    create: bool
    """Whether to create the CNAME record."""

    remove: tuple[DnsRecord, ...]
    """Records to remove before the CNAME record is created."""
