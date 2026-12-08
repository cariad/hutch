from hutch.edge_rules import make_content_type_edge_rule


def test_make_content_type_edge_rule() -> None:
    """
    Test that `make_content_type_edge_rule` sets the content type of responses.

    It sets the content type of every response but a 404.
    """

    edge_rule = make_content_type_edge_rule(
        "webmanifest",
        "application/manifest+json",
    )

    expected = {
        "ActionParameter1": "Content-Type",
        "ActionParameter2": "application/manifest+json",
        "ActionType": 5,
        "Description": "Serve .webmanifest files as application/manifest+json",
        "Enabled": True,
        "TriggerMatchingType": 1,
        "Triggers": [
            {
                "PatternMatches": [
                    "webmanifest",
                ],
                "PatternMatchingType": 0,
                "Type": 3,
            },
            {
                "PatternMatches": [
                    "404",
                ],
                "PatternMatchingType": 2,
                "Type": 8,
            },
        ],
    }

    assert edge_rule.model_dump() == expected
