from pydantic import BaseModel

from .pull_zone import PullZone


class PullZoneList(BaseModel):
    """
    A list of pull zones from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/list-pull-zones.
    """

    CurrentPage: int
    """This page index."""

    HasMoreItems: bool
    """Indicates whether or not there's at least one more page of items."""

    Items: list[PullZone] | None
    """Pull zones."""
