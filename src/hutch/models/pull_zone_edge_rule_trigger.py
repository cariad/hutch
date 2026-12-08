from pydantic import BaseModel


class PullZoneEdgeRuleTrigger(BaseModel):
    """
    A pull zone edge rule's trigger for the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/pull-zone/addupdate-edge-rule.
    """

    PatternMatches: list[str] | None
    """
    Patterns to match.

    For a URL trigger, each pattern is a full URL, including its scheme, in which `*`
    matches any sequence of characters.
    """

    PatternMatchingType: int
    """
    How many patterns must match for the trigger to match.

    - 0 = Any
    - 1 = All
    - 2 = None
    """

    Type: int
    """
    What the trigger matches.

    - 0 = URL
    - 1 = Request Header
    - 2 = Response Header
    - 3 = URL Extension
    - 4 = Country Code
    - 5 = Remote IP
    - 6 = URL Query String
    - 7 = Random Chance
    - 8 = Status Code
    - 9 = Request Method
    - 10 = Cookie Value
    - 11 = Country State Code
    - 12 = Origin Retry Attempt Count
    - 13 = Origin Connection Error
    """
