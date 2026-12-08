from pydantic import BaseModel


class PullZoneSettings(BaseModel):
    """
    The pull zone settings that Hutch has opinions on, for the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/pull-zone/update-pull-zone.
    """

    CacheControlMaxAgeOverride: int | None
    """Maximum cache age."""

    CacheControlPublicMaxAgeOverride: int | None
    """Maximum browser cache age."""

    CacheErrorResponses: bool | None
    """Indicates whether or not to cache error responses."""

    EnableGeoZoneAF: bool | None
    """Enable edge delivery in Africa."""

    EnableGeoZoneASIA: bool | None
    """Enable edge delivery in Asia and Oceania."""

    EnableGeoZoneEU: bool | None
    """Enable edge delivery in Europe."""

    EnableGeoZoneSA: bool | None
    """Enable edge delivery in South America."""

    EnableGeoZoneUS: bool | None
    """Enable edge delivery in North America."""

    OriginType: int | None
    """
    Origin type.

    - 0 = Origin URL
    - 1 = DNS Accelerate
    - 2 = Storage Zone
    - 3 = Load Balancer
    - 4 = Edge Script
    - 5 = Magic Containers
    - 6 = Push Zone
    """

    RoutingFilters: list[str] | None
    """List of routing filters."""

    StorageZoneId: int | None
    """ID of the origin storage zone."""

    TlsSecurityLevel: int | None
    """
    The minimum TLS security level.

    - 0 = Legacy
    - 1 = Compatible
    - 2 = Modern Only
    """

    Type: int | None
    """
    The type of the pull zone.

    - 0 = Premium
    - 1 = Volume
    """

    UseBackgroundUpdate: bool | None
    """Indicates whether or not the cache updates in the background."""

    UseStaleWhileOffline: bool | None
    """Indicates whether or not to serve a stale cache while the origin is offline."""

    UseStaleWhileUpdating: bool | None
    """Indicates whether or not to serve a stale cache while updating."""
