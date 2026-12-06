from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_set_content_type(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `set_content_type` sets the content type of all but 404 responses."""

    requests.expect.post(
        "/pullzone/456/edgerules/addOrUpdate",
        json={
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
        },
    ).with_response(status=201)

    bunny.set_content_type(456, "webmanifest", "application/manifest+json")
