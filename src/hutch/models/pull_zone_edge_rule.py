from typing import Any

from .add_pull_zone_edge_rule import AddPullZoneEdgeRule


class PullZoneEdgeRule(AddPullZoneEdgeRule):
    """
    A pull zone's edge rule from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/get-pull-zone.
    """

    ActionParameter3: str | None
    """Third action parameter. Hutch's own edge rules never have one."""

    ExtraActions: list[dict[str, Any]] | None
    """
    Actions to take as well as the main one.

    Hutch's own edge rules never have any.
    """

    Guid: str
    """Edge rule ID."""

    ReadOnly: bool
    """Indicates whether or not bunny.net refuses to change or delete the edge rule."""
