from collections.abc import Mapping
from os import environ
from typing import Any

import requests

from hutch.exceptions import NoApiKey


class Client:
    """bunny.net API client."""

    def __init__(self, api_key: str | None = None) -> None:
        """
        Initialise the client.

        Args:
            api_key: bunny.net API key. Read from the `BUNNY_API_KEY`
                environment variable if omitted.
        """

        api_key = api_key or environ.get("BUNNY_API_KEY")

        if not api_key:
            raise NoApiKey()

        self.headers = {
            "AccessKey": api_key,
        }

        self.host = "api.bunny.net"
        self.protocol = "https"

    def get(
        self,
        *path: str,
        params: Mapping[str, str] | None = None,
    ) -> Any:
        """
        Get a response from a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.
            params: Query parameters.

        Returns:
            API response.

        Raises:
            HTTPError: The request failed or was redirected.
            Timeout: The server didn't respond within the client's timeout.
        """

        url = self.make_url(*path)

        response = requests.get(
            url,
            allow_redirects=False,  # Don't let the API key leak.
            headers=self.headers,
            params=params,
            timeout=3,
        )

        if 300 <= response.status_code < 400:
            raise requests.HTTPError(
                f"Refusing to follow HTTP {response.status_code} redirect from {url}",
                response=response,
            )

        response.raise_for_status()

        return response.json()

    def make_url(self, *path: str) -> str:
        """
        Make a fully-qualified URL to a bunny.net API endpoint.

        Args:
            path: Path segments, which will be joined with slashes.

        Returns:
            Fully-qualified URL to a bunny.net API endpoint.
        """

        resource = "/".join([p.strip("/") for p in path])
        return f"{self.protocol}://{self.host}/{resource}"
