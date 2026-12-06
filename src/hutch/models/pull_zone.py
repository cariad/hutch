from .pull_zone_edge_rule import PullZoneEdgeRule
from .pull_zone_hostname import PullZoneHostname
from .pull_zone_settings import PullZoneSettings


class PullZone(PullZoneSettings):
    """
    A pull zone from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/get-pull-zone.
    """

    EdgeRules: list[PullZoneEdgeRule] | None
    """Edge rules."""

    Hostnames: list[PullZoneHostname] | None
    """Hostnames."""

    Id: int
    """Pull zone ID."""

    Name: str | None
    """Name."""
