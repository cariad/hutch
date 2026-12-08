from hutch.bunny.connection import Connection
from hutch.domains import normalize_domain
from hutch.models import (
    AddDnsRecord,
    DnsRecord,
    DnsZone,
    DnsZoneList,
    DnsZoneRecords,
)


class DnsZones(Connection):
    """bunny.net API methods for DNS zones and their records."""

    def create_cname_record(
        self,
        dns_zone_id: int,
        name: str,
        value: str,
    ) -> None:
        """
        Create a CNAME record in a DNS zone.

        Args:
            dns_zone_id: ID of the DNS zone.
            name: Record name, relative to the DNS zone's domain. Empty for the domain
                itself.
            value: Domain the record points at.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.put(
            "dnszone",
            dns_zone_id,
            "records",
            body=AddDnsRecord(
                Accelerated=False,
                Name=name,
                Type=2,  # CNAME
                Value=value,
            ),
        )

    def delete_dns_record(
        self,
        dns_zone_id: int,
        dns_record_id: int,
    ) -> None:
        """
        Delete a DNS record from a DNS zone.

        Args:
            dns_zone_id: ID of the DNS zone.
            dns_record_id: ID of the DNS record.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.delete(
            "dnszone",
            dns_zone_id,
            "records",
            dns_record_id,
        )

    def get_dns_records(self, dns_zone_id: int) -> list[DnsRecord]:
        """
        Get a DNS zone's records.

        Args:
            dns_zone_id: ID of the DNS zone.

        Returns:
            DNS records.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        response = self.get(
            "dnszone",
            dns_zone_id,
            model=DnsZoneRecords,
        )

        return response.Records or []

    def get_dns_zone_by_domain(self, domain: str) -> DnsZone | None:
        """
        Get a DNS zone by its domain name.

        Args:
            domain: Domain of the DNS zone to get.

        Returns:
            DNS zone if one was found, otherwise `None`.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        domain = normalize_domain(domain)
        page = 1

        while True:
            response = self.get(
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
