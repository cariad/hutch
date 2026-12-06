from pydantic import BaseModel


class PullZoneHostname(BaseModel):
    """
    A pull zone's hostname from the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/get-pull-zone.
    """

    ForceSSL: bool
    """Indicates whether or not the hostname redirects HTTP requests to HTTPS."""

    HasCertificate: bool
    """Indicates whether or not the hostname has a certificate."""

    Id: int
    """Hostname ID."""

    IsSystemHostname: bool
    """
    Indicates whether or not bunny.net made the hostname.

    Every pull zone has one system hostname, at `b-cdn.net`. The rest are custom.
    """

    Value: str | None
    """Hostname."""
