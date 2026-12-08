from pydantic import RootModel

from .storage_zone import StorageZone


class StorageZoneList(RootModel[list[StorageZone]]):
    """
    A list of storage zones from the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/storage-zone/list-storage-zones.
    """
