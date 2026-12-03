from pydantic import BaseModel

from .dns_zone import DnsZone


class ListDnsZones(BaseModel):
    """
    A list of DNS zones from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/dns-zone/list-dns-zones.
    """

    CurrentPage: int
    """This page index."""

    HasMoreItems: bool
    """Indicates whether or not there's at least one more page of items."""

    Items: list[DnsZone] | None
    """DNS zones."""
