from pydantic import BaseModel


class SetPullZoneForceSsl(BaseModel):
    """
    A pull zone hostname's Force SSL setting to set via the bunny.net API.

    Referenced from https://bunny.net/docs/api-reference/core/pull-zone/set-force-ssl.
    """

    Hostname: str
    """Hostname."""

    ForceSSL: bool
    """Indicates whether or not the hostname redirects HTTP requests to HTTPS."""
