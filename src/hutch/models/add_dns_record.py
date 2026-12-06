from pydantic import BaseModel


class AddDnsRecord(BaseModel):
    """
    A DNS record to add to a DNS zone via the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/dns-zone/add-dns-record.
    """

    Accelerated: bool | None
    """Indicates whether or not bunny.net's CDN serves the record's traffic."""

    Name: str | None
    """Record name, relative to the DNS zone's domain. Empty for the apex domain."""

    Type: int | None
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
