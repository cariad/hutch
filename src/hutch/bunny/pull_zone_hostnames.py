from hutch.bunny.connection import Connection
from hutch.domains import normalize_domain
from hutch.models import AddPullZoneCustomHostname, SetPullZoneForceSsl


class PullZoneHostnames(Connection):
    """bunny.net API methods for pull zone hostnames."""

    def add_pull_zone_hostname(
        self,
        pull_zone_id: int,
        hostname: str,
    ) -> None:
        """
        Add a custom hostname to a pull zone.

        Args:
            pull_zone_id: ID of the pull zone.
            hostname: Hostname to add.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "pullzone",
            pull_zone_id,
            "addHostname",
            body=AddPullZoneCustomHostname(
                Hostname=normalize_domain(hostname),
            ),
        )

    def load_free_certificate(self, hostname: str) -> None:
        """
        Request a free certificate for a pull zone hostname.

        Args:
            hostname: Hostname to request a certificate for.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.get(
            "pullzone",
            "loadFreeCertificate",
            params={
                "hostname": normalize_domain(hostname),
            },
            timeout=30,
        )

    def set_force_ssl(
        self,
        pull_zone_id: int,
        hostname: str,
        *,
        force_ssl: bool,
    ) -> None:
        """
        Set whether a pull zone hostname redirects HTTP requests to HTTPS.

        Args:
            pull_zone_id: ID of the pull zone.
            hostname: Hostname.
            force_ssl: Whether the hostname redirects HTTP requests to HTTPS.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "pullzone",
            pull_zone_id,
            "setForceSSL",
            body=SetPullZoneForceSsl(
                ForceSSL=force_ssl,
                Hostname=normalize_domain(hostname),
            ),
        )
