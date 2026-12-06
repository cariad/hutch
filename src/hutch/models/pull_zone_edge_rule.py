from .update_pull_zone_edge_rule import UpdatePullZoneEdgeRule


class PullZoneEdgeRule(UpdatePullZoneEdgeRule):
    """
    A pull zone's edge rule from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/get-pull-zone.
    """

    ReadOnly: bool
    """Indicates whether or not bunny.net refuses to change or delete the edge rule."""
