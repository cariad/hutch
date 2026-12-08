from hutch.edge_rules import make_redirect_edge_rule


def test_make_redirect_edge_rule() -> None:
    """
    Test that `make_redirect_edge_rule` redirects every request for a hostname.

    The hostname and the domain redirected to are normalised.
    """

    edge_rule = make_redirect_edge_rule(
        "Cariad-Engineering-20261205123456.B-CDN.net.",
        "Cariad.Engineering.",
    )

    expected = {
        "ActionParameter1": "https://cariad.engineering{{path}}",
        "ActionParameter2": "301",
        "ActionType": 1,
        "Description": (
            "Redirect cariad-engineering-20261205123456.b-cdn.net to cariad.engineering"
        ),
        "Enabled": True,
        "TriggerMatchingType": 1,
        "Triggers": [
            {
                "PatternMatches": [
                    "*://cariad-engineering-20261205123456.b-cdn.net/*",
                ],
                "PatternMatchingType": 0,
                "Type": 0,
            },
        ],
    }

    assert edge_rule.model_dump() == expected


def test_make_redirect_edge_rule__except_acme_challenges() -> None:
    """Test that `make_redirect_edge_rule` can leave ACME challenges unredirected."""

    edge_rule = make_redirect_edge_rule(
        "WWW.Cariad.Engineering.",
        "cariad.engineering",
        except_acme_challenges=True,
    )

    expected = {
        "ActionParameter1": "https://cariad.engineering{{path}}",
        "ActionParameter2": "301",
        "ActionType": 1,
        "Description": "Redirect www.cariad.engineering to cariad.engineering",
        "Enabled": True,
        "TriggerMatchingType": 1,
        "Triggers": [
            {
                "PatternMatches": [
                    "*://www.cariad.engineering/*",
                ],
                "PatternMatchingType": 0,
                "Type": 0,
            },
            {
                "PatternMatches": [
                    "*://www.cariad.engineering/.well-known/acme-challenge/*",
                ],
                "PatternMatchingType": 2,
                "Type": 0,
            },
        ],
    }

    assert edge_rule.model_dump() == expected
