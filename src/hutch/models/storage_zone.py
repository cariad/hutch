from pydantic import BaseModel


class StorageZone(BaseModel):
    """
    A storage zone from the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/storage-zone/get-storage-zone.
    """

    Custom404FilePath: str | None
    """
    Path to a custom 404 page.

    For example, "/404.html".
    """

    Id: int
    """Storage zone ID."""

    Name: str | None
    """Storage zone name."""
