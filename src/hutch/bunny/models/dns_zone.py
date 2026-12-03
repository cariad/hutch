from pydantic import BaseModel


class DnsZone(BaseModel):
    """
    A DNS zone response from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/dns-zone/list-dns-zones.
    """

    Domain: str | None
    """Domain name."""

    Id: int
    """DNS Zone ID."""
