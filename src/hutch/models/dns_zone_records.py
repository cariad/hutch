from pydantic import BaseModel

from .dns_record import DnsRecord


class DnsZoneRecords(BaseModel):
    """
    A DNS zone's records from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/dns-zone/get-dns-zone.
    """

    Records: list[DnsRecord] | None
    """DNS records."""
