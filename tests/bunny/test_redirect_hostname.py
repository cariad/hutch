from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_redirect_hostname(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `redirect_hostname` redirects every request for a normalised hostname."""

    requests.expect.post(
        "/pullzone/456/edgerules/addOrUpdate",
        json={
            "ActionParameter1": "https://cariad.engineering{{path}}",
            "ActionParameter2": "301",
            "ActionType": 1,
            "Description": (
                "Redirect cariadengineering-20261205123456.b-cdn.net to "
                "cariad.engineering"
            ),
            "Enabled": True,
            "TriggerMatchingType": 1,
            "Triggers": [
                {
                    "PatternMatches": [
                        "*://cariadengineering-20261205123456.b-cdn.net/*",
                    ],
                    "PatternMatchingType": 0,
                    "Type": 0,
                },
            ],
        },
    ).with_response(status=201)

    bunny.redirect_hostname(
        456,
        "CariadEngineering-20261205123456.B-CDN.net.",
        "Cariad.Engineering.",
    )


def test_redirect_hostname__except_acme_challenges(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `redirect_hostname` can leave ACME challenges unredirected."""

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

    bunny.redirect_hostname(
        456,
        "WWW.Cariad.Engineering.",
        "cariad.engineering",
        except_acme_challenges=True,
    )
