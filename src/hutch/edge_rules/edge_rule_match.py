from dataclasses import dataclass

from hutch.models import AddPullZoneEdgeRule, PullZoneEdgeRule


@dataclass(frozen=True)
class EdgeRuleMatch:
    """How a pull zone's edge rules compare with the ones Hutch wants."""

    missing: tuple[AddPullZoneEdgeRule, ...]
    """Edge rules Hutch wants that the pull zone doesn't have."""

    unwanted: tuple[PullZoneEdgeRule, ...]
    """Edge rules the pull zone has that Hutch doesn't want."""
