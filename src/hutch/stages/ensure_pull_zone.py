import logging

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.models import PullZone, StorageZone
from hutch.opinions import find_wrong_pull_zone_settings, make_pull_zone_settings
from hutch.placeholders import make_placeholder_pull_zone
from hutch.step import step
from hutch.website import Website

logger = logging.getLogger(__name__)


def ensure_pull_zone(
    bunny: Bunny,
    website: Website,
    pull_zone: PullZone | None,
    storage_zone: StorageZone,
    *,
    deploy: bool,
) -> PullZone:
    """
    Make sure a website has a pull zone with the settings Hutch wants.

    Args:
        bunny: bunny.net API client.
        website: Website.
        pull_zone: The website's pull zone, if it has one.
        storage_zone: The website's storage zone, which is the pull zone's origin.
        deploy: Whether to make changes. They're only previewed otherwise.

    Returns:
        The website's pull zone, or a placeholder for the one that a preview
        would create.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    settings = make_pull_zone_settings(storage_zone.Id)

    with step("Checking pull zone...", deploy=deploy) as checking:
        if pull_zone is None:
            if checking.should(Change.CREATE):
                pull_zone = bunny.create_pull_zone(website.domain, settings)
            else:
                pull_zone = make_placeholder_pull_zone(settings)

    with step("Checking pull zone settings...", deploy=deploy) as checking:
        wrong = find_wrong_pull_zone_settings(pull_zone, settings)

        if wrong:
            logger.debug("Pull zone settings to update: %s", ", ".join(wrong))

        if wrong and checking.should(Change.UPDATE):
            bunny.update_pull_zone(pull_zone.Id, settings)

    return pull_zone
