from .pull_zone_settings import PullZoneSettings


class AddPullZone(PullZoneSettings):
    """
    A pull zone to add via the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/add-pull-zone.
    """

    Name: str
    """The pull zone's name."""
