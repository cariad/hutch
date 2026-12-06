from hutch.bunny.connection import Connection
from hutch.models import (
    AddStorageZone,
    StorageZone,
    StorageZoneList,
    UpdateStorageZone,
)


class StorageZones(Connection):
    """bunny.net API methods for storage zones."""

    def create_storage_zone_for_domain(self, domain: str) -> StorageZone:
        """
        Create a storage zone for a domain.

        Args:
            domain: Domain to create a storage zone for.

        Returns:
            Storage zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        def create(name: str) -> StorageZone:
            add_body = AddStorageZone(
                Name=name,
                Region="DE",
                ReplicationRegions=[
                    "BR",
                    "CZ",
                    "ES",
                    "HK",
                    "JH",
                    "JP",
                    "LA",
                    "MI",
                    "NY",
                    "SE",
                    "SG",
                    "SYD",
                    "UK",
                    "WA",
                ],
                StorageZoneType=0,
                ZoneTier=1,
            )

            return self.post(
                "storagezone",
                body=add_body,
                model=StorageZone,
            )

        storage_zone, _ = self._create_with_unique_name(
            domain,
            create=create,
            description="storage zone",
            name_taken="storagezone.name_taken",
        )

        return storage_zone

    def list_storage_zones(self) -> list[StorageZone]:
        """
        List every storage zone in the bunny.net account.

        Returns:
            Storage zones.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        response = self.get(
            "storagezone",
            model=StorageZoneList,
            timeout=30,
        )

        return response.root

    def update_storage_zone(
        self,
        storage_zone_id: int,
        storage_zone: UpdateStorageZone,
    ) -> None:
        """
        Update a storage zone.

        Args:
            storage_zone_id: ID of the storage zone.
            storage_zone: What to change in the storage zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "storagezone",
            storage_zone_id,
            body=storage_zone,
        )
