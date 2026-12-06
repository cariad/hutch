from hutch.models import PullZone, PullZoneSettings

CUSTOM_404_FILE_PATH = "/404.html"
"""Path, in a storage zone, to the page that Hutch serves for missing files."""


def find_wrong_pull_zone_settings(
    pull_zone: PullZone,
    settings: PullZoneSettings,
) -> tuple[str, ...]:
    """
    Find a pull zone's settings that aren't what Hutch wants.

    Args:
        pull_zone: Pull zone.
        settings: The settings Hutch wants.

    Returns:
        Names of the settings that differ, in alphabetical order.
    """

    wrong: list[str] = []

    for name in sorted(PullZoneSettings.model_fields):
        actual = getattr(pull_zone, name)
        wanted = getattr(settings, name)

        # The order of routing filters has no meaning.
        if name == "RoutingFilters":
            actual = sorted(actual or [])
            wanted = sorted(wanted or [])

        if actual != wanted:
            wrong.append(name)

    return tuple(wrong)


def make_pull_zone_settings(storage_zone_id: int) -> PullZoneSettings:
    """
    Make the settings Hutch wants a pull zone to have.

    Args:
        storage_zone_id: ID of the origin storage zone.

    Returns:
        Pull zone settings.
    """

    return PullZoneSettings(
        # Cache for 5 minutes by default — edge rules override this for immutable
        # files.
        CacheControlMaxAgeOverride=300,
        # Don't cache in browsers by default — always check with the pull zone. Edge
        # rules override this for immutable files.
        CacheControlPublicMaxAgeOverride=0,
        CacheErrorResponses=False,
        EnableGeoZoneAF=True,
        EnableGeoZoneASIA=True,
        EnableGeoZoneEU=True,
        EnableGeoZoneSA=True,
        EnableGeoZoneUS=True,
        OriginType=2,  # Storage zone
        RoutingFilters=["all"],
        StorageZoneId=storage_zone_id,
        TlsSecurityLevel=2,  # Modern only
        Type=0,  # Premium
        UseBackgroundUpdate=True,
        UseStaleWhileOffline=True,
        UseStaleWhileUpdating=True,
    )
