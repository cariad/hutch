from hutch.models import PullZone, PullZoneSettings, StorageZone

PLACEHOLDER_NAME = "preview"
"""Name of a storage zone or pull zone that a preview stands in for."""


def make_placeholder_pull_zone(settings: PullZoneSettings) -> PullZone:
    """
    Make a stand-in for the pull zone that a preview would create.

    A preview creates nothing, but its later steps still need a pull zone to
    compare with what Hutch wants.

    Args:
        settings: The settings the pull zone would be created with.

    Returns:
        Pull zone with no hostnames or edge rules, whose ID isn't a real one.
    """

    return PullZone(
        **settings.model_dump(),
        EdgeRules=[],
        Hostnames=[],
        Id=0,
        Name=PLACEHOLDER_NAME,
    )


def make_placeholder_storage_zone() -> StorageZone:
    """
    Make a stand-in for the storage zone that a preview would create.

    Returns:
        Storage zone with no custom 404 page, whose ID isn't a real one.
    """

    return StorageZone(
        Custom404FilePath=None,
        Id=0,
        Name=PLACEHOLDER_NAME,
    )
