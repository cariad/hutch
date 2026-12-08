from pydantic import BaseModel

from .pull_zone_edge_rule_trigger import PullZoneEdgeRuleTrigger


class AddPullZoneEdgeRule(BaseModel):
    """
    An edge rule to add to a pull zone via the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/pull-zone/addupdate-edge-rule.
    """

    ActionParameter1: str | None
    """
    First action parameter.

    For a redirect, this is the URL to redirect to.
    """

    ActionParameter2: str | None
    """
    Second action parameter.

    For a redirect, this is the HTTP status code to redirect with.
    """

    ActionType: int
    """
    Action.

    - 0 = Force SSL
    - 1 = Redirect
    - 2 = Origin URL
    - 3 = Override Cache Time
    - 4 = Block Request
    - 5 = Set Response Header
    - 6 = Set Request Header
    - 7 = Force Download
    - 8 = Disable Token Authentication
    - 9 = Enable Token Authentication
    - 10 = Override Cache Time Public
    - 11 = Ignore Query String
    - 12 = Disable Optimizer
    - 13 = Force Compression
    - 14 = Set Status Code
    - 15 = Bypass Perma-Cache
    - 16 = Override Browser Cache Time
    - 17 = Origin Storage
    - 18 = Set Network Rate Limit
    - 19 = Set Connection Limit
    - 20 = Set Requests Per Second Limit
    - 21 = Run Edge Script
    - 22 = Origin Magic Containers
    - 23 = Disable WAF
    - 24 = Retry Origin
    - 25 = Override Browser Cache Response Header
    - 26 = Remove Browser Cache Response Header
    - 27 = Disable Shield Challenge
    - 28 = Disable Shield
    - 29 = Disable Shield Bot Detection
    - 30 = Bypass AWS S3 Authentication
    - 31 = Disable Shield Access Lists
    - 32 = Disable Shield Rate Limiting
    - 33 = Enable Request Coalescing
    - 34 = Disable Request Coalescing
    - 35 = Use Load Balancer
    - 36 = Force Load Balancer Sticky Session Mode
    - 37 = Strip Cookies Client To Origin
    """

    Description: str | None
    """Description."""

    Enabled: bool
    """Indicates whether or not the edge rule is enabled."""

    TriggerMatchingType: int
    """
    How many triggers must match for the edge rule to act.

    - 0 = Any
    - 1 = All
    - 2 = None
    """

    Triggers: list[PullZoneEdgeRuleTrigger] | None
    """Triggers."""
