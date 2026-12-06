from hutch.bunny.dns_zones import DnsZones
from hutch.bunny.pull_zone_edge_rules import PullZoneEdgeRules
from hutch.bunny.pull_zone_hostnames import PullZoneHostnames
from hutch.bunny.pull_zones import PullZones
from hutch.bunny.storage_zones import StorageZones


class Bunny(
    DnsZones,
    PullZoneEdgeRules,
    PullZoneHostnames,
    PullZones,
    StorageZones,
):
    """bunny.net API client."""
