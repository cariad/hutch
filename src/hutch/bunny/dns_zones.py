from hutch.models import DnsZone, DnsZoneList

from ..client import Client
from ..domains import normalize_domain


def get_dns_zone_by_domain(client: Client, domain: str) -> DnsZone | None:
    """
    Get a DNS zone by its domain name.

    Args:
        client: bunny.net API client.
        domain: Domain of the DNS zone to get.

    Returns:
        DNS zone if one was found, otherwise `None`.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    domain = normalize_domain(domain)
    page = 1

    while True:
        response = client.get(
            "dnszone",
            model=DnsZoneList,
            params={
                "page": str(page),
                "search": domain,
            },
        )

        if response.Items:
            for zone in response.Items:
                if zone.Domain and normalize_domain(zone.Domain) == domain:
                    return zone

        if not response.HasMoreItems:
            return None

        page += 1
