from hutch.bunny.connection import Connection
from hutch.models import AddPullZoneEdgeRule, UpdatePullZoneEdgeRule


class PullZoneEdgeRules(Connection):
    """bunny.net API methods for pull zone edge rules."""

    def add_edge_rule(
        self,
        pull_zone_id: int,
        edge_rule: AddPullZoneEdgeRule,
    ) -> None:
        """
        Add an edge rule to a pull zone.

        Args:
            pull_zone_id: ID of the pull zone.
            edge_rule: Edge rule to add.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "pullzone",
            pull_zone_id,
            "edgerules",
            "addOrUpdate",
            body=edge_rule,
        )

    def delete_edge_rule(
        self,
        pull_zone_id: int,
        edge_rule_id: str,
    ) -> None:
        """
        Delete an edge rule from a pull zone.

        Args:
            pull_zone_id: ID of the pull zone.
            edge_rule_id: ID of the edge rule.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.delete(
            "pullzone",
            pull_zone_id,
            "edgerules",
            edge_rule_id,
        )

    def update_edge_rule(
        self,
        pull_zone_id: int,
        edge_rule_id: str,
        edge_rule: AddPullZoneEdgeRule,
    ) -> None:
        """
        Replace what a pull zone's edge rule does with another edge rule.

        The edge rule keeps its ID, and loses any third action parameter and extra
        actions it had.

        Args:
            pull_zone_id: ID of the pull zone.
            edge_rule_id: ID of the edge rule to replace.
            edge_rule: Edge rule to replace it with.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        body = UpdatePullZoneEdgeRule(
            **edge_rule.model_dump(),
            ActionParameter3=None,
            ExtraActions=[],
            Guid=edge_rule_id,
        )

        self.post(
            "pullzone",
            pull_zone_id,
            "edgerules",
            "addOrUpdate",
            body=body,
        )
