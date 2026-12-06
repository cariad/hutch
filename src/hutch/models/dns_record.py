from pydantic import BaseModel


class DnsRecord(BaseModel):
    """
    A DNS record from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/dns-zone/get-dns-zone.
    """

    Accelerated: bool
    """Indicates whether or not bunny.net's CDN serves the record's traffic."""

    Disabled: bool
    """Indicates whether or not bunny.net leaves the record out of its answers."""

    Id: int
    """DNS record ID."""

    Name: str | None
    """Record name, relative to the DNS zone's domain. Empty for the apex domain."""

    Type: int
    """
    Record type.

    - 0 = A
    - 1 = AAAA
    - 2 = CNAME
    - 3 = TXT
    - 4 = MX
    - 5 = Redirect
    - 6 = Flatten
    - 7 = Pull Zone
    - 8 = SRV
    - 9 = CAA
    - 10 = PTR
    - 11 = Script
    - 12 = NS
    - 13 = SVCB
    - 14 = HTTPS
    - 15 = TLSA
    """

    Value: str | None
    """Record value."""
