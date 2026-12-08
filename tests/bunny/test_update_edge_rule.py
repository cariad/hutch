from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.edge_rules import make_content_type_edge_rule


def test_update_edge_rule(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """
    Test that `update_edge_rule` replaces a pull zone's edge rule.

    Whatever Hutch never sets is cleared.
    """

    requests.expect.post(
        "/pullzone/456/edgerules/addOrUpdate",
        json={
            "ActionParameter1": "Content-Type",
            "ActionParameter2": "application/manifest+json",
            "ActionParameter3": None,
            "ActionType": 5,
            "Description": "Serve .webmanifest files as application/manifest+json",
            "Enabled": True,
            "ExtraActions": [],
            "Guid": "guid-3",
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
        },
    ).with_response(status=201)

    edge_rule = make_content_type_edge_rule("webmanifest", "application/manifest+json")

    bunny.update_edge_rule(456, "guid-3", edge_rule)
