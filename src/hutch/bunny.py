import logging
from collections.abc import Mapping
from datetime import datetime
from os import environ
from time import sleep
from typing import overload

import requests
from pydantic import BaseModel, ValidationError

from hutch.domains import normalize_domain
from hutch.exceptions import BunnyError, NoApiKey
from hutch.models import (
    AddStorageZone,
    DnsZone,
    DnsZoneList,
    PullZone,
    PullZoneList,
    StorageZone,
    UpdateStorageZone,
)

logger = logging.getLogger(__name__)


class Bunny:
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

    @overload
    def _request[T: BaseModel](
        self,
        method: str,
        *path: object,
        model: type[T],
        json: Mapping[str, object] | None = None,
        params: Mapping[str, str] | None = None,
    ) -> T: ...

    @overload
    def _request(
        self,
        method: str,
        *path: object,
        model: None = None,
        json: Mapping[str, object] | None = None,
        params: Mapping[str, str] | None = None,
    ) -> None: ...

    def _request[T: BaseModel](
        self,
        method: str,
        *path: object,
        model: type[T] | None = None,
        json: Mapping[str, object] | None = None,
        params: Mapping[str, str] | None = None,
    ) -> T | None:
        """
        Make a request to a bunny.net API endpoint.

        Args:
            method: HTTP method.
            path: Path to the endpoint.
            model: Pydantic model to fit the response to. If omitted, the
                response is expected to have no body and is not read.
            json: JSON-serialisable body.
            params: Query parameters.

        Returns:
            API response, fitted to `model`, or `None` if `model` is omitted.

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
            raise BunnyError(cause=ex) from ex

        if response.status_code >= 300:
            raise BunnyError(response=response)

        if model is None:
            return None

        try:
            body = response.json()

        except requests.JSONDecodeError as ex:
            raise BunnyError(
                cause=ex,
                response=response,
            ) from ex

        try:
            return model.model_validate(body)

        except ValidationError as ex:
            raise BunnyError(
                cause=ex,
                response=response,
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

    def create_storage_zone_for_domain(self, domain: str) -> StorageZone:
        """
        Create a storage zone for a domain.

        Args:
            domain: Domain to create a storage zone for.

        Returns:
            Storage zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        domain = normalize_domain(domain)
        attempt = 0

        while True:
            attempt += 1
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            name = f"{domain}-{timestamp}".replace(".", "")

            add_body = AddStorageZone(
                Name=name,
                Region="DE",
                ReplicationRegions=[
                    "BR",
                    "CZ",
                    "ES",
                    "HK",
                    "JH",
                    "JP",
                    "LA",
                    "MI",
                    "NY",
                    "SE",
                    "SG",
                    "SYD",
                    "UK",
                    "WA",
                ],
                StorageZoneType=0,
                ZoneTier=1,
            )

            try:
                storage_zone = self.post(
                    "storagezone",
                    body=add_body,
                    model=StorageZone,
                )

                break

            except BunnyError as ex:
                res = ex.response

                try:
                    name_taken = (
                        res is not None
                        and res.json().get("ErrorKey") == "storagezone.name_taken"
                    )

                except requests.JSONDecodeError:
                    name_taken = False

                if name_taken and attempt < 5:
                    logger.debug(
                        "A storage zone named %s already exists; trying again",
                        add_body.Name,
                    )

                    sleep(1)
                    continue

                raise

        update_body = UpdateStorageZone(
            Custom404FilePath="/404.html",
        )

        self.post(
            "storagezone",
            storage_zone.Id,
            body=update_body,
        )

        return storage_zone

    def get_dns_zone_by_domain(self, domain: str) -> DnsZone | None:
        """
        Get a DNS zone by its domain name.

        Args:
            domain: Domain of the DNS zone to get.

        Returns:
            DNS zone if one was found, otherwise `None`.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        domain = normalize_domain(domain)
        page = 1

        while True:
            response = self.get(
                "dnszone",
                model=DnsZoneList,
                params={
                    "page": str(page),
                    "search": domain,
                },
            )

            if response.Items:
                for zone in response.Items:
                    if zone.Domain and normalize_domain(zone.Domain) == domain:
                        return zone

            if not response.HasMoreItems:
                return None

            page += 1

    def get_pull_zone_by_domain(self, domain: str) -> PullZone | None:
        """
        Get the pull zone that serves a domain name.

        Args:
            domain: Domain of the pull zone to get.

        Returns:
            Pull zone if one was found, otherwise `None`.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        domain = normalize_domain(domain)
        page = 1

        while True:
            response = self.get(
                "pullzone",
                model=PullZoneList,
                params={
                    "page": str(page),
                    "search": domain,
                },
            )

            for zone in response.Items or []:
                for hostname in zone.Hostnames or []:
                    if hostname.Value and normalize_domain(hostname.Value) == domain:
                        return zone

            if not response.HasMoreItems:
                return None

            page += 1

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
