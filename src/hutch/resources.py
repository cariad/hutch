from dataclasses import dataclass

from hutch.models import PullZone, StorageZone


@dataclass
class Resources:
    """
    A website's pull zone and storage zone, while its planned changes are made.

    A planned change that creates one records it here, so the changes after it can
    use its ID and name.
    """

    pull_zone: PullZone | None
    """The website's pull zone, if it has one yet."""

    storage_zone: StorageZone | None
    """The website's storage zone, if it has one yet."""

    def get_pull_zone(self) -> PullZone:
        """
        Get the website's pull zone.

        Returns:
            Pull zone.

        Raises:
            RuntimeError: The pull zone hasn't been created yet.
        """

        if self.pull_zone is None:
            raise RuntimeError("The pull zone hasn't been created yet")

        return self.pull_zone

    def get_storage_zone(self) -> StorageZone:
        """
        Get the website's storage zone.

        Returns:
            Storage zone.

        Raises:
            RuntimeError: The storage zone hasn't been created yet.
        """

        if self.storage_zone is None:
            raise RuntimeError("The storage zone hasn't been created yet")

        return self.storage_zone
