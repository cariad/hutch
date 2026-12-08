from hutch.edge_rules import make_immutable_edge_rules


def test_make_immutable_edge_rules() -> None:
    """
    Test that `make_immutable_edge_rules` caches successful responses.

    They're cached by both the pull zone and browsers.
    """

    pull_zone_edge_rule, browser_edge_rule = make_immutable_edge_rules("css")

    expected_triggers = [
        {
            "PatternMatches": [
                "css",
            ],
            "PatternMatchingType": 0,
            "Type": 3,
        },
        {
            "PatternMatches": [
                "200",
                "206",
                "304",
            ],
            "PatternMatchingType": 0,
            "Type": 8,
        },
    ]

    expected_browser = {
        "ActionParameter1": "Cache-Control",
        "ActionParameter2": "public, max-age=31536000, immutable",
        "ActionType": 5,
        "Description": "Cache .css files for a year in browsers",
        "Enabled": True,
        "TriggerMatchingType": 1,
        "Triggers": expected_triggers,
    }

    expected_pull_zone = {
        "ActionParameter1": "31536000",
        "ActionParameter2": None,
        "ActionType": 3,
        "Description": "Cache .css files for a year in the pull zone",
        "Enabled": True,
        "TriggerMatchingType": 1,
        "Triggers": expected_triggers,
    }

    assert browser_edge_rule.model_dump() == expected_browser
    assert pull_zone_edge_rule.model_dump() == expected_pull_zone
