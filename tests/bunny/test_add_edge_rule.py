from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.edge_rules import make_redirect_edge_rule


def test_add_edge_rule(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `add_edge_rule` adds an edge rule to a pull zone."""

    requests.expect.post(
        "/pullzone/456/edgerules/addOrUpdate",
        json={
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
        },
    ).with_response(status=201)

    edge_rule = make_redirect_edge_rule(
        "www.cariad.engineering",
        "cariad.engineering",
        except_acme_challenges=True,
    )

    bunny.add_edge_rule(456, edge_rule)
