import logging
from collections.abc import Callable, Mapping
from datetime import datetime
from os import environ
from time import sleep
from typing import overload

import requests
from pydantic import BaseModel, ValidationError

from hutch.exceptions import BunnyError, NoApiKey
from hutch.unique_names import make_unique_name

logger = logging.getLogger(__name__)


class Connection:
    """Connection to the bunny.net API: authentication, URLs and requests."""

    def __init__(self, api_key: str | None = None) -> None:
        """
        Initialise the connection.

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

    def _create_with_unique_name[T](
        self,
        domain: str,
        *,
        create: Callable[[str], T],
        description: str,
        name_taken: str,
    ) -> tuple[T, str]:
        """
        Create a resource with a unique name derived from a domain.

        Tries again with a new name if bunny.net says the name is taken.

        Args:
            domain: Domain to derive the name from.
            create: Function that creates the resource with a given name.
            description: Kind of resource being created, for logging.
            name_taken: bunny.net error key that means the name is taken.

        Returns:
            Whatever `create` returns, and its unique name.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        attempt = 0

        while True:
            attempt += 1
            name = make_unique_name(domain, datetime.now())

            try:
                return create(name), name

            except BunnyError as ex:
                if ex.error_key != name_taken or attempt >= 5:
                    raise

            logger.debug(
                "A %s named %s already exists; trying again",
                description,
                name,
            )

            sleep(1)

    @overload
    def _request[T: BaseModel](
        self,
        method: str,
        *path: object,
        model: type[T],
        body: BaseModel | None = None,
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> T: ...

    @overload
    def _request(
        self,
        method: str,
        *path: object,
        model: None = None,
        body: BaseModel | None = None,
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> None: ...

    def _request[T: BaseModel](
        self,
        method: str,
        *path: object,
        model: type[T] | None = None,
        body: BaseModel | None = None,
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> T | None:
        """
        Make a request to a bunny.net API endpoint.

        Args:
            method: HTTP method.
            path: Path to the endpoint.
            model: Pydantic model to fit the response to. If omitted, the
                response is expected to have no body and is not read.
            body: Body to send.
            params: Query parameters.
            timeout: Seconds to wait for bunny.net to respond.

        Returns:
            API response, fitted to `model`, or `None` if `model` is omitted.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        url = self.make_url(*path)

        json = (
            body.model_dump(
                exclude_unset=True,
                mode="json",
            )
            if body
            else None
        )

        try:
            response = requests.request(
                method,
                url,
                allow_redirects=False,  # Don't let the API key leak to other endpoints.
                headers=self.headers,
                json=json,
                params=params,
                timeout=timeout,
            )

        except requests.RequestException as ex:
            raise BunnyError(cause=ex) from ex

        if response.status_code >= 300:
            raise BunnyError(response=response)

        if model is None:
            return None

        try:
            return model.model_validate(response.json())

        except (requests.JSONDecodeError, ValidationError) as ex:
            raise BunnyError(
                cause=ex,
                response=response,
            ) from ex

    def delete(self, *path: object) -> None:
        """
        Delete a resource via a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self._request("DELETE", *path)

    @overload
    def get[T: BaseModel](
        self,
        *path: object,
        model: type[T],
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> T: ...

    @overload
    def get(
        self,
        *path: object,
        model: None = None,
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> None: ...

    def get[T: BaseModel](
        self,
        *path: object,
        model: type[T] | None = None,
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> T | None:
        """
        Get a response from a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.
            model: Pydantic model to fit the response to. If omitted, the
                response's body is not read.
            params: Query parameters.
            timeout: Seconds to wait for bunny.net to respond.

        Returns:
            API response, fitted to `model`, or `None` if `model` is omitted.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        return self._request(
            "GET",
            *path,
            model=model,
            params=params,
            timeout=timeout,
        )

    def make_url(self, *path: object) -> str:
        """
        Make a fully-qualified URL to a bunny.net API endpoint.

        Args:
            path: Path segments, which will be joined with slashes.

        Returns:
            Fully-qualified URL to a bunny.net API endpoint.
        """

        resource = "/".join([str(p).strip("/") for p in path])
        return f"{self.protocol}://{self.host}/{resource}"

    @overload
    def post[T: BaseModel](
        self,
        *path: object,
        model: type[T],
        body: BaseModel | None = None,
    ) -> T: ...

    @overload
    def post(
        self,
        *path: object,
        model: None = None,
        body: BaseModel | None = None,
    ) -> None: ...

    def post[T: BaseModel](
        self,
        *path: object,
        model: type[T] | None = None,
        body: BaseModel | None = None,
    ) -> T | None:
        """
        Post to a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.
            model: Pydantic model to fit the response to. If omitted, the
                response is expected to have no body and is not read.
            body: Body to post.

        Returns:
            API response, fitted to `model`, or `None` if `model` is omitted.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        return self._request(
            "POST",
            *path,
            body=body,
            model=model,
        )

    @overload
    def put[T: BaseModel](
        self,
        *path: object,
        model: type[T],
        body: BaseModel | None = None,
    ) -> T: ...

    @overload
    def put(
        self,
        *path: object,
        model: None = None,
        body: BaseModel | None = None,
    ) -> None: ...

    def put[T: BaseModel](
        self,
        *path: object,
        model: type[T] | None = None,
        body: BaseModel | None = None,
    ) -> T | None:
        """
        Put to a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.
            model: Pydantic model to fit the response to. If omitted, the
                response is expected to have no body and is not read.
            body: Body to put.

        Returns:
            API response, fitted to `model`, or `None` if `model` is omitted.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        return self._request(
            "PUT",
            *path,
            body=body,
            model=model,
        )
