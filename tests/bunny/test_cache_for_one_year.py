from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_cache_for_one_year(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `cache_for_one_year` caches responses in both caches."""

    triggers = [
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

    requests.expect.post(
        "/pullzone/456/edgerules/addOrUpdate",
        json={
            "ActionParameter1": "31536000",
            "ActionParameter2": None,
            "ActionType": 3,
            "Description": "Cache .css files for a year in the pull zone",
            "Enabled": True,
            "TriggerMatchingType": 1,
            "Triggers": triggers,
        },
    ).with_response(status=201)

    requests.expect.post(
        "/pullzone/456/edgerules/addOrUpdate",
        json={
            "ActionParameter1": "Cache-Control",
            "ActionParameter2": "public, max-age=31536000, immutable",
            "ActionType": 5,
            "Description": "Cache .css files for a year in browsers",
            "Enabled": True,
            "TriggerMatchingType": 1,
            "Triggers": triggers,
        },
    ).with_response(status=201)

    bunny.cache_for_one_year(456, "css")
