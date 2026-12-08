from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    pair_edge_rules,
)
from tests.models import make_edge_rule


def test_pair_edge_rules() -> None:
    """
    Test that `pair_edge_rules` pairs a missing edge rule with its older version.

    The older version is paired even when it isn't the first unwanted edge rule.
    """

    css_in_pull_zone = make_immutable_edge_rules("css")[0]
    js_in_pull_zone, js_in_browsers = make_immutable_edge_rules("js")

    older = make_edge_rule(js_in_browsers, "guid-2", action_parameter_3="extra")
    unrelated = make_edge_rule(css_in_pull_zone, "guid-1")

    pairs = pair_edge_rules([js_in_pull_zone, js_in_browsers], [unrelated, older])

    expected = (
        (js_in_browsers, older),
        (js_in_pull_zone, unrelated),
    )

    assert pairs == expected


def test_pair_edge_rules__fewer_missing() -> None:
    """
    Test that `pair_edge_rules` leaves unwanted edge rules unpaired.

    This happens when there are more unwanted edge rules than missing ones.
    """

    in_pull_zone, in_browsers = make_immutable_edge_rules("js")
    missing = make_content_type_edge_rule("mjs", "text/javascript")

    first = make_edge_rule(in_pull_zone, "guid-1")
    second = make_edge_rule(in_browsers, "guid-2")

    pairs = pair_edge_rules([missing], [first, second])

    expected = ((missing, first),)

    assert pairs == expected


def test_pair_edge_rules__more_missing() -> None:
    """
    Test that `pair_edge_rules` leaves missing edge rules unpaired.

    This happens when there are more missing edge rules than unwanted ones.
    """

    in_pull_zone, in_browsers = make_immutable_edge_rules("png")
    unwanted = make_edge_rule(make_immutable_edge_rules("js")[0], "guid-1")

    pairs = pair_edge_rules([in_pull_zone, in_browsers], [unwanted])

    expected = ((in_pull_zone, unwanted),)

    assert pairs == expected


def test_pair_edge_rules__none_unwanted() -> None:
    """Test that `pair_edge_rules` pairs nothing when no edge rules are unwanted."""

    pairs = pair_edge_rules(make_immutable_edge_rules("png"), [])

    assert pairs == ()
