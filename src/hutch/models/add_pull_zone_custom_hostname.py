from pydantic import BaseModel


class AddPullZoneCustomHostname(BaseModel):
    """
    A custom hostname to add to a pull zone via the bunny.net API.

    Referenced from
    https://bunny.net/docs/api-reference/core/pull-zone/add-custom-hostname.
    """

    Hostname: str
    """Hostname."""
