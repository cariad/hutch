from functools import partial

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.models import StorageZone, UpdateStorageZone
from hutch.opinions import CUSTOM_404_FILE_PATH
from hutch.planned_change import PlannedChange
from hutch.resources import Resources
from hutch.website import Website


def _create_storage_zone(
    bunny: Bunny,
    resources: Resources,
    *,
    domain: str,
) -> None:
    """
    Create a website's storage zone, and have it serve Hutch's 404 page.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone, to record the new
            storage zone in.
        domain: The website's domain.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    resources.storage_zone = bunny.create_storage_zone_for_domain(domain)
    _set_404_page(bunny, resources)


def _set_404_page(bunny: Bunny, resources: Resources) -> None:
    """
    Have a website's storage zone serve Hutch's 404 page.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.update_storage_zone(
        resources.get_storage_zone().Id,
        UpdateStorageZone(
            Custom404FilePath=CUSTOM_404_FILE_PATH,
        ),
    )


def plan_storage_zone(
    website: Website,
    storage_zone: StorageZone | None,
) -> list[PlannedChange]:
    """
    Plan the changes that give a website a storage zone that serves Hutch's 404 page.

    A new storage zone is given the 404 page as part of its creation.

    Args:
        website: Website.
        storage_zone: The website's storage zone, if it has one.

    Returns:
        Planned changes, in the order to make them.
    """

    if storage_zone is None:
        return [
            PlannedChange(
                apply=partial(_create_storage_zone, domain=website.domain),
                kind=Change.CREATE,
                text=t"Create a storage zone",
            ),
        ]

    if storage_zone.Custom404FilePath != CUSTOM_404_FILE_PATH:
        return [
            PlannedChange(
                apply=_set_404_page,
                kind=Change.UPDATE,
                text=t"Serve {CUSTOM_404_FILE_PATH} when a file is missing",
            ),
        ]

    return []
