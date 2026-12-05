from pydantic import BaseModel

from .pull_zone_hostname import PullZoneHostname


class PullZone(BaseModel):
    """
    A pull zone from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/get-pull-zone.
    """

    Hostnames: list[PullZoneHostname] | None
    """Hostnames."""

    Id: int
    """Pull zone ID."""

    Name: str | None
    """Name."""
