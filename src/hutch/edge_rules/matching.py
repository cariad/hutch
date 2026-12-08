from collections.abc import Hashable, Sequence

from hutch.models import AddPullZoneEdgeRule, PullZoneEdgeRule

from .edge_rule_match import EdgeRuleMatch


def get_edge_rule_key(edge_rule: AddPullZoneEdgeRule) -> Hashable:
    """
    Get a key for comparing edge rules.

    Two edge rules that do the same thing give equal keys, whatever order their triggers
    and patterns are in. Only what Hutch sets on an edge rule is compared.

    Args:
        edge_rule: Edge rule.

    Returns:
        Comparison key.
    """

    triggers = sorted(
        (
            tuple(sorted(trigger.PatternMatches or [])),
            trigger.PatternMatchingType,
            trigger.Type,
        )
        for trigger in edge_rule.Triggers or []
    )

    return (
        edge_rule.ActionParameter1 or "",
        edge_rule.ActionParameter2 or "",
        edge_rule.ActionType,
        edge_rule.Description or "",
        edge_rule.Enabled,
        edge_rule.TriggerMatchingType,
        tuple(triggers),
    )


def match_edge_rules(
    existing: Sequence[PullZoneEdgeRule],
    wanted: Sequence[AddPullZoneEdgeRule],
) -> EdgeRuleMatch:
    """
    Compare a pull zone's edge rules with the ones Hutch wants.

    Each edge rule Hutch wants is matched with one existing edge rule that does the same
    thing, so copies of it are unwanted. An existing edge rule that does anything more
    than Hutch's own never matches. Edge rules that bunny.net refuses to delete are
    never unwanted.

    Args:
        existing: The pull zone's edge rules.
        wanted: The edge rules Hutch wants.

    Returns:
        The edge rules that are missing, and the ones that are unwanted.
    """

    unmatched = list(existing)
    missing: list[AddPullZoneEdgeRule] = []

    for wanted_edge_rule in wanted:
        key = get_edge_rule_key(wanted_edge_rule)

        match = next(
            (
                edge_rule
                for edge_rule in unmatched
                if not edge_rule.ActionParameter3
                and not edge_rule.ExtraActions
                and get_edge_rule_key(edge_rule) == key
            ),
            None,
        )

        if match is None:
            missing.append(wanted_edge_rule)
        else:
            unmatched.remove(match)

    return EdgeRuleMatch(
        missing=tuple(missing),
        unwanted=tuple(edge_rule for edge_rule in unmatched if not edge_rule.ReadOnly),
    )


def pair_edge_rules(
    missing: Sequence[AddPullZoneEdgeRule],
    unwanted: Sequence[PullZoneEdgeRule],
) -> tuple[tuple[AddPullZoneEdgeRule, PullZoneEdgeRule], ...]:
    """
    Pair missing edge rules with unwanted ones to replace in place.

    Replacing an unwanted edge rule with a missing one, rather than adding the missing
    one, keeps the pull zone under bunny.net's limit on edge rules.

    A missing edge rule is paired with an unwanted one that has the same description
    first, since that's most likely an older version of it. Missing edge rules that are
    left are paired with unwanted ones that are left, in order. An edge rule that's left
    over on either side isn't paired.

    Args:
        missing: Edge rules Hutch wants that the pull zone doesn't have.
        unwanted: Edge rules the pull zone has that Hutch doesn't want.

    Returns:
        Each missing edge rule that's paired, with the unwanted edge rule it replaces.
    """

    pairs: list[tuple[AddPullZoneEdgeRule, PullZoneEdgeRule]] = []
    unpaired_missing: list[AddPullZoneEdgeRule] = []
    unpaired_unwanted = list(unwanted)

    for missing_edge_rule in missing:
        older = next(
            (
                edge_rule
                for edge_rule in unpaired_unwanted
                if edge_rule.Description == missing_edge_rule.Description
            ),
            None,
        )

        if older is None:
            unpaired_missing.append(missing_edge_rule)
        else:
            unpaired_unwanted.remove(older)
            pairs.append((missing_edge_rule, older))

    pairs.extend(zip(unpaired_missing, unpaired_unwanted, strict=False))

    return tuple(pairs)
