from pydantic import BaseModel


class AddStorageZone(BaseModel):
    """
    A storage zone to add via the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/storage-zone/add-storage-zone.
    """

    Name: str
    """Storage zone name."""
