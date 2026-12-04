from pydantic import BaseModel


class StorageZone(BaseModel):
    """
    A storage zone from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/storage-zone/get-storage-zone.
    """

    Name: str | None
    """Storage zone name."""
