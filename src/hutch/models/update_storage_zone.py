from pydantic import BaseModel


class UpdateStorageZone(BaseModel):
    """
    A storage zone to update via the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/storage-zone/update-storage-zone.
    """

    Custom404FilePath: str | None
    """
    Path to a custom 404 page.

    For example, "/404.html".
    """
