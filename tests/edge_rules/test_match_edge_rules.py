from hutch.edge_rules import (
    EdgeRuleMatch,
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
    match_edge_rules,
)
from hutch.models import PullZoneEdgeRule, PullZoneEdgeRuleTrigger
from tests.models import make_edge_rule


def test_match_edge_rules(edge_rules: list[PullZoneEdgeRule]) -> None:
    """Test that `match_edge_rules` finds nothing to change when every edge rule is there."""

    wanted = [
        *make_immutable_edge_rules("woff2"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("css"),
        make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        make_redirect_edge_rule(
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
    ]

    match = match_edge_rules(edge_rules, wanted)

    expected = EdgeRuleMatch(
        missing=(),
        unwanted=(),
    )

    assert match == expected


def test_match_edge_rules__action_parameter_3() -> None:
    """Test that `match_edge_rules` never matches an edge rule with a third parameter."""

    wanted = make_content_type_edge_rule("webmanifest", "application/manifest+json")
    existing = make_edge_rule(wanted, "guid-1", action_parameter_3="60")

    match = match_edge_rules([existing], [wanted])

    expected = EdgeRuleMatch(
        missing=(wanted,),
        unwanted=(existing,),
    )

    assert match == expected


def test_match_edge_rules__disabled() -> None:
    """Test that `match_edge_rules` doesn't match a disabled edge rule."""

    wanted = make_content_type_edge_rule("webmanifest", "application/manifest+json")

    existing = make_edge_rule(wanted, "guid-1").model_copy(
        update={
            "Enabled": False,
        },
    )

    match = match_edge_rules([existing], [wanted])

    expected = EdgeRuleMatch(
        missing=(wanted,),
        unwanted=(existing,),
    )

    assert match == expected


def test_match_edge_rules__duplicate() -> None:
    """Test that `match_edge_rules` doesn't want copies of an edge rule."""

    wanted = make_content_type_edge_rule("webmanifest", "application/manifest+json")
    first = make_edge_rule(wanted, "guid-1")
    second = make_edge_rule(wanted, "guid-2")
    third = make_edge_rule(wanted, "guid-3")

    match = match_edge_rules([first, second, third], [wanted])

    expected = EdgeRuleMatch(
        missing=(),
        unwanted=(second, third),
    )

    assert match == expected


def test_match_edge_rules__extra_actions() -> None:
    """Test that `match_edge_rules` never matches an edge rule with extra actions."""

    wanted = make_content_type_edge_rule("webmanifest", "application/manifest+json")

    existing = make_edge_rule(
        wanted,
        "guid-1",
        extra_actions=[{"ActionType": 0}],
    )

    match = match_edge_rules([existing], [wanted])

    expected = EdgeRuleMatch(
        missing=(wanted,),
        unwanted=(existing,),
    )

    assert match == expected


def test_match_edge_rules__missing() -> None:
    """Test that `match_edge_rules` finds the edge rules a pull zone doesn't have."""

    content_type = make_content_type_edge_rule("mjs", "text/javascript")
    pull_zone_cache, browser_cache = make_immutable_edge_rules("css")

    existing = [
        make_edge_rule(pull_zone_cache, "guid-1"),
    ]

    match = match_edge_rules(
        existing,
        [pull_zone_cache, browser_cache, content_type],
    )

    expected = EdgeRuleMatch(
        missing=(browser_cache, content_type),
        unwanted=(),
    )

    assert match == expected


def test_match_edge_rules__nothing_wanted() -> None:
    """Test that `match_edge_rules` doesn't want any edge rule when Hutch wants none."""

    existing = make_edge_rule(
        make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        "guid-1",
    )

    match = match_edge_rules([existing], [])

    expected = EdgeRuleMatch(
        missing=(),
        unwanted=(existing,),
    )

    assert match == expected


def test_match_edge_rules__order() -> None:
    """Test that `match_edge_rules` ignores the order of triggers and patterns."""

    wanted, _ = make_immutable_edge_rules("css")

    existing = make_edge_rule(wanted, "guid-1").model_copy(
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

    match = match_edge_rules([existing], [wanted])

    expected = EdgeRuleMatch(
        missing=(),
        unwanted=(),
    )

    assert match == expected


def test_match_edge_rules__read_only() -> None:
    """Test that `match_edge_rules` never finds a read-only edge rule unwanted."""

    wanted = make_content_type_edge_rule("webmanifest", "application/manifest+json")

    read_only = make_edge_rule(
        make_content_type_edge_rule("mjs", "text/javascript"),
        "guid-1",
        read_only=True,
    )

    match = match_edge_rules([read_only], [wanted])

    expected = EdgeRuleMatch(
        missing=(wanted,),
        unwanted=(),
    )

    assert match == expected


def test_match_edge_rules__stale(edge_rules: list[PullZoneEdgeRule]) -> None:
    """Test that `match_edge_rules` doesn't want edge rules that Hutch no longer makes."""

    wanted = [
        make_redirect_edge_rule(
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("woff2"),
    ]

    match = match_edge_rules(edge_rules, wanted)

    expected = EdgeRuleMatch(
        missing=(),
        unwanted=(edge_rules[2], edge_rules[5], edge_rules[6]),
    )

    assert match == expected
