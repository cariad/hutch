import logging
from collections.abc import Iterator
from time import sleep

from hutch.bunny.connection import Connection
from hutch.exceptions import BunnyError
from hutch.models import (
    AddPullZone,
    PullZone,
    PullZoneList,
    PullZoneSettings,
)

logger = logging.getLogger(__name__)


class PullZones(Connection):
    """bunny.net API methods for pull zones."""

    def _get_pull_zones(self, search: str | None = None) -> Iterator[PullZone]:
        """
        Get pull zones, a page at a time.

        Args:
            search: Term to search for. Every pull zone is got if omitted.

        Yields:
            Each pull zone, or each one that bunny.net matched to the search term.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        page = 1

        while True:
            params = {
                "page": str(page),
            }

            if search is not None:
                params["search"] = search

            response = self.get(
                "pullzone",
                model=PullZoneList,
                params=params,
                # A page of pull zones carries all their edge rules, so it's slow.
                timeout=30,
            )

            yield from response.Items or []

            if not response.HasMoreItems:
                return

            page += 1

    def create_pull_zone(
        self,
        domain: str,
        settings: PullZoneSettings,
    ) -> PullZone:
        """
        Create a pull zone.

        Args:
            domain: Domain to create a pull zone for.
            settings: Settings to create the pull zone with.

        Returns:
            Pull zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        def create(name: str) -> None:
            body = AddPullZone(
                **settings.model_dump(),
                Name=name,
            )

            self.post("pullzone", body=body)

        _, name = self._create_with_unique_name(
            domain,
            create=create,
            description="pull zone",
            name_taken="pullzone.name_taken",
        )

        # bunny.net doesn't respond with the new pull zone after we create it, so we
        # need to look it up to get its ID. But! If we check too early, the API won't
        # always know it exists yet, so we keep checking until it does.
        retries = 0

        while (pull_zone := self.get_pull_zone_by_name(name)) is None:
            if retries >= 30:
                raise BunnyError(
                    message=(
                        f"Created pull zone {name}, but bunny.net still didn't know "
                        "about it after 30 seconds. This is probably a temporary "
                        "bunny.net issue, so please try again later."
                    ),
                )

            retries += 1

            logger.debug("Pull zone %s not found yet; checking again", name)
            sleep(1)

        return pull_zone

    def get_pull_zone(self, pull_zone_id: int) -> PullZone:
        """
        Get a pull zone.

        Args:
            pull_zone_id: ID of the pull zone.

        Returns:
            Pull zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        return self.get(
            "pullzone",
            pull_zone_id,
            model=PullZone,
        )

    def get_pull_zone_by_name(self, name: str) -> PullZone | None:
        """
        Get a pull zone by its name.

        Args:
            name: Name of the pull zone to get.

        Returns:
            Pull zone if one was found, otherwise `None`.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        for pull_zone in self._get_pull_zones(name):
            if pull_zone.Name == name:
                return pull_zone

        return None

    def list_pull_zones(self) -> list[PullZone]:
        """
        List every pull zone in the bunny.net account.

        Returns:
            Pull zones.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        return list(self._get_pull_zones())

    def update_pull_zone(
        self,
        pull_zone_id: int,
        settings: PullZoneSettings,
    ) -> None:
        """
        Update a pull zone's settings.

        Args:
            pull_zone_id: ID of the pull zone.
            settings: Settings to give the pull zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "pullzone",
            pull_zone_id,
            body=settings,
        )
