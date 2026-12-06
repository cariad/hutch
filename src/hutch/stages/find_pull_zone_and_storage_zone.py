from hutch.bunny import Bunny
from hutch.discovery import choose_pull_zone, choose_storage_zone
from hutch.models import PullZone, StorageZone
from hutch.step import step
from hutch.website import Website


def find_pull_zone_and_storage_zone(
    bunny: Bunny,
    website: Website,
) -> tuple[PullZone | None, StorageZone | None]:
    """
    Find the pull zone and storage zone that a website already has.

    That includes any that an unfinished deployment created, so the deployment
    carries on from where it stopped.

    Args:
        bunny: bunny.net API client.
        website: Website.

    Returns:
        The website's pull zone and storage zone. Each is `None` if the website
        doesn't have one yet.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
        StepFailed: The website's domains are hostnames of different pull zones.
    """

    with step("Finding pull zone..."):
        pull_zones = bunny.list_pull_zones()
        pull_zone = choose_pull_zone(pull_zones, website)

        if pull_zone:
            # A listed pull zone could be out of date, so get it afresh.
            pull_zone = bunny.get_pull_zone(pull_zone.Id)

    with step("Finding storage zone..."):
        storage_zone = choose_storage_zone(
            pull_zone,
            pull_zones,
            bunny.list_storage_zones(),
            website,
        )

    return pull_zone, storage_zone
