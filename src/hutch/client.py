from collections.abc import Mapping
from logging import getLogger
from os import environ

import requests
from pydantic import BaseModel, ValidationError

from hutch.exceptions import BunnyError, NoApiKey

logger = getLogger(__name__)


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

    def _request[T: BaseModel](
        self,
        method: str,
        *path: str,
        model: type[T],
        json: Mapping[str, object] | None = None,
        params: Mapping[str, str] | None = None,
    ) -> T:
        """
        Make a request to a bunny.net API endpoint.

        Args:
            method: HTTP method.
            path: Path to the endpoint.
            model: Pydantic model to fit the response to.
            json: JSON-serialisable body.
            params: Query parameters.

        Returns:
            API response, fitted to `model`.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        url = self.make_url(*path)

        try:
            response = requests.request(
                method,
                url,
                allow_redirects=False,  # Don't let the API key leak to other endpoints.
                headers=self.headers,
                json=json,
                params=params,
                timeout=3,
            )

        except requests.RequestException as ex:
            raise BunnyError("Couldn't communicate with bunny.net: %s", ex) from ex

        if 300 <= response.status_code < 400:
            raise BunnyError(
                "Refusing to follow HTTP %d redirect from %s",
                response.status_code,
                response.url,
            )

        if response.status_code >= 400:
            raise BunnyError(
                "bunny.net responded HTTP %d to %s (%s)",
                response.status_code,
                response.url,
                response.text or "no explanation",
            )

        try:
            body = response.json()
            logger.debug("%s %s: HTTP %s", method, url, response.status_code)

        except requests.JSONDecodeError as ex:
            raise BunnyError(
                "bunny.net responded to %s with a body that isn't JSON: %s",
                response.url,
                ex,
            ) from ex

        try:
            return model.model_validate(body)

        except ValidationError as ex:
            raise BunnyError(
                "bunny.net responded to %s with a body that doesn't fit %s: %s",
                response.url,
                model.__name__,
                ex,
            ) from ex

    def get[T: BaseModel](
        self,
        *path: str,
        model: type[T],
        params: Mapping[str, str] | None = None,
    ) -> T:
        """
        Get a response from a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.
            model: Pydantic model to fit the response to.
            params: Query parameters.

        Returns:
            API response, fitted to `model`.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        return self._request(
            "GET",
            *path,
            model=model,
            params=params,
        )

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

    def post[T: BaseModel](
        self,
        *path: str,
        model: type[T],
        body: BaseModel | None = None,
    ) -> T:
        """
        Post to a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.
            model: Pydantic model to fit the response to.
            body: Body to post.

        Returns:
            API response, fitted to `model`.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        json = (
            body.model_dump(
                exclude_unset=True,
                mode="json",
            )
            if body
            else None
        )

        return self._request(
            "POST",
            *path,
            json=json,
            model=model,
        )
