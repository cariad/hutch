from pydantic import BaseModel


class AddStorageZone(BaseModel):
    """
    A storage zone to add via the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/storage-zone/add-storage-zone.
    """

    Name: str
    """Storage zone name."""

    Region: str
    """Region in which to create the storage zone."""

    ReplicationRegions: list[str]
    """Regions in which to replicate the storage zone."""

    StorageZoneType: int
    """
    S3 API compatibility support.

    - 0 = Not Supported
    - 1 = Supported
    """

    ZoneTier: int
    """
    Storage tier.

    - 0 = Standard
    - 1 = Edge (SSD)
    """
