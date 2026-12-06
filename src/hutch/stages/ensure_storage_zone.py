from hutch.bunny import Bunny
from hutch.change import Change
from hutch.models import StorageZone, UpdateStorageZone
from hutch.opinions import CUSTOM_404_FILE_PATH
from hutch.placeholders import make_placeholder_storage_zone
from hutch.step import step
from hutch.website import Website


def ensure_storage_zone(
    bunny: Bunny,
    website: Website,
    storage_zone: StorageZone | None,
    *,
    deploy: bool,
) -> StorageZone:
    """
    Make sure a website has a storage zone that serves Hutch's 404 page.

    Args:
        bunny: bunny.net API client.
        website: Website.
        storage_zone: The website's storage zone, if it has one.
        deploy: Whether to make changes. They're only previewed otherwise.

    Returns:
        The website's storage zone, or a placeholder for the one that a preview
        would create.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    with step("Checking storage zone...", deploy=deploy) as checking:
        if storage_zone is None:
            if checking.should(Change.CREATE):
                storage_zone = bunny.create_storage_zone_for_domain(website.domain)
            else:
                storage_zone = make_placeholder_storage_zone()

    with step("Checking storage zone's 404 page...", deploy=deploy) as checking:
        wrong = storage_zone.Custom404FilePath != CUSTOM_404_FILE_PATH

        if wrong and checking.should(Change.UPDATE):
            bunny.update_storage_zone(
                storage_zone.Id,
                UpdateStorageZone(
                    Custom404FilePath=CUSTOM_404_FILE_PATH,
                ),
            )

    return storage_zone
