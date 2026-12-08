from typing import Any

from .add_pull_zone_edge_rule import AddPullZoneEdgeRule


class UpdatePullZoneEdgeRule(AddPullZoneEdgeRule):
    """
    An edge rule to change in a pull zone via the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/pull-zone/addupdate-edge-rule.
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
