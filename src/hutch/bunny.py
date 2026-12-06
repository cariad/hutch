import logging
from collections.abc import Callable, Iterator, Mapping
from datetime import datetime
from os import environ
from time import sleep
from typing import overload

import requests
from pydantic import BaseModel, ValidationError

from hutch.domains import normalize_domain
from hutch.exceptions import BunnyError, NoApiKey
from hutch.models import (
    AddDnsRecord,
    AddPullZone,
    AddPullZoneCustomHostname,
    AddPullZoneEdgeRule,
    AddStorageZone,
    DnsRecord,
    DnsZone,
    DnsZoneList,
    DnsZoneRecords,
    PullZone,
    PullZoneList,
    PullZoneSettings,
    SetPullZoneForceSsl,
    StorageZone,
    StorageZoneList,
    UpdateStorageZone,
)
from hutch.unique_names import make_unique_name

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

    def add_edge_rule(
        self,
        pull_zone_id: int,
        edge_rule: AddPullZoneEdgeRule,
    ) -> None:
        """
        Add an edge rule to a pull zone.

        Args:
            pull_zone_id: ID of the pull zone.
            edge_rule: Edge rule to add.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "pullzone",
            pull_zone_id,
            "edgerules",
            "addOrUpdate",
            body=edge_rule,
        )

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

    def create_cname_record(
        self,
        dns_zone_id: int,
        name: str,
        value: str,
    ) -> None:
        """
        Create a CNAME record in a DNS zone.

        Args:
            dns_zone_id: ID of the DNS zone.
            name: Record name, relative to the DNS zone's domain. Empty for the
                domain itself.
            value: Domain the record points at.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.put(
            "dnszone",
            dns_zone_id,
            "records",
            body=AddDnsRecord(
                Accelerated=False,
                Name=name,
                Type=2,  # CNAME
                Value=value,
            ),
        )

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

        def create(name: str) -> StorageZone:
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

            return self.post(
                "storagezone",
                body=add_body,
                model=StorageZone,
            )

        storage_zone, _ = self._create_with_unique_name(
            domain,
            create=create,
            description="storage zone",
            name_taken="storagezone.name_taken",
        )

        return storage_zone

    def delete(self, *path: object) -> None:
        """
        Delete a resource via a bunny.net API endpoint.

        Args:
            path: Path to the endpoint.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self._request("DELETE", *path)

    def delete_dns_record(
        self,
        dns_zone_id: int,
        dns_record_id: int,
    ) -> None:
        """
        Delete a DNS record from a DNS zone.

        Args:
            dns_zone_id: ID of the DNS zone.
            dns_record_id: ID of the DNS record.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.delete(
            "dnszone",
            dns_zone_id,
            "records",
            dns_record_id,
        )

    def delete_edge_rule(
        self,
        pull_zone_id: int,
        edge_rule_id: str,
    ) -> None:
        """
        Delete an edge rule from a pull zone.

        Args:
            pull_zone_id: ID of the pull zone.
            edge_rule_id: ID of the edge rule.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.delete(
            "pullzone",
            pull_zone_id,
            "edgerules",
            edge_rule_id,
        )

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

    def get_dns_records(self, dns_zone_id: int) -> list[DnsRecord]:
        """
        Get a DNS zone's records.

        Args:
            dns_zone_id: ID of the DNS zone.

        Returns:
            DNS records.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        response = self.get(
            "dnszone",
            dns_zone_id,
            model=DnsZoneRecords,
        )

        return response.Records or []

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

    def list_storage_zones(self) -> list[StorageZone]:
        """
        List every storage zone in the bunny.net account.

        Returns:
            Storage zones.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        response = self.get(
            "storagezone",
            model=StorageZoneList,
            timeout=30,
        )

        return response.root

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

    def update_storage_zone(
        self,
        storage_zone_id: int,
        storage_zone: UpdateStorageZone,
    ) -> None:
        """
        Update a storage zone.

        Args:
            storage_zone_id: ID of the storage zone.
            storage_zone: What to change in the storage zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "storagezone",
            storage_zone_id,
            body=storage_zone,
        )
