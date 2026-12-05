from pydantic import BaseModel


class PullZoneHostname(BaseModel):
    """
    A pull zone's hostname from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/get-pull-zone.
    """

    Id: int
    """Hostname ID."""

    Value: str | None
    """Hostname."""
