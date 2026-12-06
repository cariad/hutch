from typing import Any

from pytest import mark, param

from hutch.edge_rules import get_edge_rule_key, make_immutable_edge_rules
from hutch.models import AddPullZoneEdgeRule, PullZoneEdgeRuleTrigger
from tests.models import make_edge_rule


def test_get_edge_rule_key() -> None:
    """Test that `get_edge_rule_key` gives equal keys to equal edge rules."""

    a, _ = make_immutable_edge_rules("css")
    b, _ = make_immutable_edge_rules("css")

    assert get_edge_rule_key(a) == get_edge_rule_key(b)


@mark.parametrize(
    "update",
    [
        param({"ActionParameter1": "60"}, id="ActionParameter1"),
        param({"ActionParameter2": "60"}, id="ActionParameter2"),
        param({"ActionType": 16}, id="ActionType"),
        param({"Description": "Cache .css files"}, id="Description"),
        param({"Enabled": False}, id="Enabled"),
        param({"TriggerMatchingType": 0}, id="TriggerMatchingType"),
        param(
            {
                "Triggers": [
                    PullZoneEdgeRuleTrigger(
                        PatternMatches=["css"],
                        PatternMatchingType=0,
                        Type=3,
                    ),
                ],
            },
            id="fewer triggers",
        ),
        param(
            {
                "Triggers": [
                    PullZoneEdgeRuleTrigger(
                        PatternMatches=["css"],
                        PatternMatchingType=0,
                        Type=3,
                    ),
                    PullZoneEdgeRuleTrigger(
                        PatternMatches=["200", "206"],
                        PatternMatchingType=0,
                        Type=8,
                    ),
                ],
            },
            id="PatternMatches",
        ),
        param(
            {
                "Triggers": [
                    PullZoneEdgeRuleTrigger(
                        PatternMatches=["css"],
                        PatternMatchingType=0,
                        Type=3,
                    ),
                    PullZoneEdgeRuleTrigger(
                        PatternMatches=["200", "206", "304"],
                        PatternMatchingType=2,
                        Type=8,
                    ),
                ],
            },
            id="PatternMatchingType",
        ),
        param(
            {
                "Triggers": [
                    PullZoneEdgeRuleTrigger(
                        PatternMatches=["css"],
                        PatternMatchingType=0,
                        Type=0,
                    ),
                    PullZoneEdgeRuleTrigger(
                        PatternMatches=["200", "206", "304"],
                        PatternMatchingType=0,
                        Type=8,
                    ),
                ],
            },
            id="Type",
        ),
    ],
)
def test_get_edge_rule_key__different(update: dict[str, Any]) -> None:
    """Test that `get_edge_rule_key` gives different keys to different edge rules."""

    a, _ = make_immutable_edge_rules("css")
    b = a.model_copy(update=update)

    assert get_edge_rule_key(a) != get_edge_rule_key(b)


def test_get_edge_rule_key__existing() -> None:
    """Test that `get_edge_rule_key` compares only what Hutch sets on an edge rule."""

    wanted, _ = make_immutable_edge_rules("css")

    existing = make_edge_rule(
        wanted,
        "guid-1",
        action_parameter_3="60",
        extra_actions=[{"ActionType": 0}],
        read_only=True,
    )

    assert get_edge_rule_key(existing) == get_edge_rule_key(wanted)


def test_get_edge_rule_key__none() -> None:
    """Test that `get_edge_rule_key` treats missing values as empty."""

    a = AddPullZoneEdgeRule(
        ActionParameter1=None,
        ActionParameter2=None,
        ActionType=0,
        Description=None,
        Enabled=True,
        TriggerMatchingType=1,
        Triggers=None,
    )

    b = AddPullZoneEdgeRule(
        ActionParameter1="",
        ActionParameter2="",
        ActionType=0,
        Description="",
        Enabled=True,
        TriggerMatchingType=1,
        Triggers=[],
    )

    assert get_edge_rule_key(a) == get_edge_rule_key(b)


def test_get_edge_rule_key__none_patterns() -> None:
    """Test that `get_edge_rule_key` treats a trigger's missing patterns as empty."""

    edge_rule, _ = make_immutable_edge_rules("css")

    a = edge_rule.model_copy(
        update={
            "Triggers": [
                PullZoneEdgeRuleTrigger(
                    PatternMatches=None,
                    PatternMatchingType=0,
                    Type=3,
                ),
            ],
        },
    )

    b = edge_rule.model_copy(
        update={
            "Triggers": [
                PullZoneEdgeRuleTrigger(
                    PatternMatches=[],
                    PatternMatchingType=0,
                    Type=3,
                ),
            ],
        },
    )

    assert get_edge_rule_key(a) == get_edge_rule_key(b)


def test_get_edge_rule_key__order() -> None:
    """Test that `get_edge_rule_key` ignores the order of triggers and patterns."""

    a, _ = make_immutable_edge_rules("css")

    b = a.model_copy(
        update={
            "Triggers": [
                PullZoneEdgeRuleTrigger(
                    PatternMatches=["304", "200", "206"],
                    PatternMatchingType=0,
                    Type=8,
                ),
                PullZoneEdgeRuleTrigger(
                    PatternMatches=["css"],
                    PatternMatchingType=0,
                    Type=3,
                ),
            ],
        },
    )

    assert get_edge_rule_key(a) == get_edge_rule_key(b)
