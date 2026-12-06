from collections.abc import Sequence

from hutch.exceptions import ProblemFound
from hutch.hostnames import find_hostname, has_custom_hostname
from hutch.models import PullZone, StorageZone
from hutch.problems import domains_in_different_pull_zones
from hutch.unique_names import is_unique_name
from hutch.website import Website


def choose_pull_zone(
    pull_zones: Sequence[PullZone],
    website: Website,
) -> PullZone | None:
    """
    Choose the pull zone that serves a website, or was created to.

    A pull zone that has either of the website's domains as a hostname serves the
    website. Otherwise, a pull zone that an unfinished deployment created for the
    website is one with a unique name for either domain and no custom hostname
    yet. The newest is chosen if there are several.

    Args:
        pull_zones: Every pull zone in the bunny.net account.
        website: Website.

    Returns:
        Pull zone, or `None` if the website doesn't have one yet.

    Raises:
        ProblemFound: The website's domains are hostnames of different pull zones.
    """

    serving = [
        pull_zone
        for pull_zone in pull_zones
        if any(find_hostname(pull_zone, hostname) for hostname in website.hostnames)
    ]

    if len(serving) > 1:
        raise ProblemFound(
            domains_in_different_pull_zones(
                website.domain,
                website.redirecting_domain,
            ),
        )

    if serving:
        return serving[0]

    unfinished = [
        pull_zone
        for pull_zone in pull_zones
        if is_unique_name(pull_zone.Name, website.hostnames)
        and not has_custom_hostname(pull_zone)
    ]

    return max(
        unfinished,
        default=None,
        key=lambda pull_zone: pull_zone.Id,
    )


def choose_storage_zone(
    pull_zone: PullZone | None,
    pull_zones: Sequence[PullZone],
    storage_zones: Sequence[StorageZone],
    website: Website,
) -> StorageZone | None:
    """
    Choose the storage zone that holds a website's files, or was created to.

    The origin of the website's pull zone holds the website's files. Otherwise, a
    storage zone that an unfinished deployment created for the website is one with
    a unique name for either of the website's domains that isn't the origin of any
    pull zone. The newest is chosen if there are several.

    Args:
        pull_zone: The website's pull zone, if it has one.
        pull_zones: Every pull zone in the bunny.net account.
        storage_zones: Every storage zone in the bunny.net account.
        website: Website.

    Returns:
        Storage zone, or `None` if the website doesn't have one yet.
    """

    if pull_zone:
        for storage_zone in storage_zones:
            if storage_zone.Id == pull_zone.StorageZoneId:
                return storage_zone

    origins = {pull_zone.StorageZoneId for pull_zone in pull_zones}

    unfinished = [
        storage_zone
        for storage_zone in storage_zones
        if is_unique_name(storage_zone.Name, website.hostnames)
        and storage_zone.Id not in origins
    ]

    return max(
        unfinished,
        default=None,
        key=lambda storage_zone: storage_zone.Id,
    )
