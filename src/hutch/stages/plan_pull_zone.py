import logging
from functools import partial

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.models import PullZone, StorageZone
from hutch.opinions import find_wrong_pull_zone_settings, make_pull_zone_settings
from hutch.planned_change import PlannedChange
from hutch.resources import Resources
from hutch.website import Website

logger = logging.getLogger(__name__)


def _create_pull_zone(
    bunny: Bunny,
    resources: Resources,
    *,
    domain: str,
) -> None:
    """
    Create a website's pull zone, with the settings Hutch wants.

    Any setting that bunny.net didn't create the pull zone with is set afterwards.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone, to record the new
            pull zone in.
        domain: The website's domain.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    settings = make_pull_zone_settings(resources.get_storage_zone().Id)
    pull_zone = bunny.create_pull_zone(domain, settings)
    resources.pull_zone = pull_zone

    if find_wrong_pull_zone_settings(pull_zone, settings):
        bunny.update_pull_zone(pull_zone.Id, settings)


def _reset_settings(bunny: Bunny, resources: Resources) -> None:
    """
    Give a website's pull zone the settings Hutch wants.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.update_pull_zone(
        resources.get_pull_zone().Id,
        make_pull_zone_settings(resources.get_storage_zone().Id),
    )


def plan_pull_zone(
    website: Website,
    pull_zone: PullZone | None,
    storage_zone: StorageZone | None,
) -> list[PlannedChange]:
    """
    Plan the changes that give a website a pull zone with the settings Hutch wants.

    Args:
        website: Website.
        pull_zone: The website's pull zone, if it has one.
        storage_zone: The website's storage zone, which is the pull zone's origin,
            if it has one.

    Returns:
        Planned changes, in the order to make them.
    """

    if pull_zone is None:
        return [
            PlannedChange(
                apply=partial(_create_pull_zone, domain=website.domain),
                kind=Change.CREATE,
                text=t"Create a pull zone",
            ),
        ]

    if storage_zone is not None:
        settings = make_pull_zone_settings(storage_zone.Id)
        wrong = find_wrong_pull_zone_settings(pull_zone, settings)

        if not wrong:
            return []

        logger.debug("Pull zone settings to update: %s", ", ".join(wrong))

    # A pull zone without a storage zone needs the new one as its origin.
    return [
        PlannedChange(
            apply=_reset_settings,
            kind=Change.UPDATE,
            text=t"Reset the pull zone's settings",
        ),
    ]
