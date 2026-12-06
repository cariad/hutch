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
    DnsZone,
    DnsZoneList,
    PullZone,
    PullZoneEdgeRuleTrigger,
    PullZoneList,
    SetPullZoneForceSsl,
    StorageZone,
    UpdateStorageZone,
)

logger = logging.getLogger(__name__)

ONE_YEAR = 31_536_000
"""One year (365 days), in seconds."""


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

    def _add_edge_rule(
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

        domain = normalize_domain(domain)
        attempt = 0

        while True:
            attempt += 1
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            name = f"{domain}-{timestamp}".replace(".", "")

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

    @staticmethod
    def _extension_triggers(extension: str) -> list[PullZoneEdgeRuleTrigger]:
        """
        Make edge rule triggers that match files with a filename extension.

        Args:
            extension: Filename extension, without a leading dot.

        Returns:
            Triggers, for an edge rule that needs all of them to match.
        """

        return [
            PullZoneEdgeRuleTrigger(
                PatternMatches=[extension],
                PatternMatchingType=0,  # Any
                Type=3,  # URL Extension
            ),
            PullZoneEdgeRuleTrigger(
                PatternMatches=["404"],
                PatternMatchingType=2,  # None
                Type=8,  # Status Code
            ),
        ]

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

    def _search_pull_zones(self, search: str) -> Iterator[PullZone]:
        """
        Search for pull zones.

        Args:
            search: Term to search for.

        Yields:
            Each pull zone that bunny.net matched to the search term.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        page = 1

        while True:
            response = self.get(
                "pullzone",
                model=PullZoneList,
                params={
                    "page": str(page),
                    "search": search,
                },
            )

            yield from response.Items or []

            if not response.HasMoreItems:
                return

            page += 1

    @staticmethod
    def _successful_extension_triggers(
        extension: str,
    ) -> list[PullZoneEdgeRuleTrigger]:
        """
        Make edge rule triggers that match successful responses for an extension.

        The triggers match files with the filename extension. A response is
        successful when its status code is 200 (OK), 206 (Partial Content), or 304
        (Not Modified).

        Args:
            extension: Filename extension, without a leading dot.

        Returns:
            Triggers, for an edge rule that needs all of them to match.
        """

        return [
            PullZoneEdgeRuleTrigger(
                PatternMatches=[extension],
                PatternMatchingType=0,  # Any
                Type=3,  # URL Extension
            ),
            PullZoneEdgeRuleTrigger(
                PatternMatches=["200", "206", "304"],
                PatternMatchingType=0,  # Any
                Type=8,  # Status Code
            ),
        ]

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

    def cache_for_one_year(
        self,
        pull_zone_id: int,
        extension: str,
    ) -> None:
        """
        Cache a pull zone's files with a filename extension for a year.

        The files are cached for a year both in the pull zone and in browsers, and
        browsers are told that the files never change. Only successful responses are
        cached for a year. Errors and "not found" responses keep the pull zone's own
        cache times, so a missing file can still be added later, and browsers don't
        keep a failure.

        Args:
            pull_zone_id: ID of the pull zone.
            extension: Filename extension, without a leading dot.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self._add_edge_rule(
            pull_zone_id,
            AddPullZoneEdgeRule(
                ActionParameter1=str(ONE_YEAR),
                ActionParameter2=None,
                ActionType=3,  # Override Cache Time
                Description=f"Cache .{extension} files for a year in the pull zone",
                Enabled=True,
                TriggerMatchingType=1,  # All
                Triggers=self._successful_extension_triggers(extension),
            ),
        )

        self._add_edge_rule(
            pull_zone_id,
            AddPullZoneEdgeRule(
                ActionParameter1="Cache-Control",
                ActionParameter2=f"public, max-age={ONE_YEAR}, immutable",
                ActionType=5,  # Set Response Header
                Description=f"Cache .{extension} files for a year in browsers",
                Enabled=True,
                TriggerMatchingType=1,  # All
                Triggers=self._successful_extension_triggers(extension),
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
        storage_zone_id: int,
    ) -> PullZone:
        """
        Create a pull zone.

        Args:
            domain: Domain to create a pull zone for.
            storage_zone_id: ID of the origin storage zone.

        Returns:
            Pull zone.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        def create(name: str) -> None:
            body = AddPullZone(
                # Cache for 5 minutes by default — name-matching rules will override
                # this for long-lived files.
                CacheControlMaxAgeOverride=300,
                # Don't cache in browsers by default — always check with the pull zone.
                # Name-matching rules will override this for long-lived files.
                CacheControlPublicMaxAgeOverride=0,
                CacheErrorResponses=False,
                EnableGeoZoneAF=True,
                EnableGeoZoneASIA=True,
                EnableGeoZoneEU=True,
                EnableGeoZoneSA=True,
                EnableGeoZoneUS=True,
                Name=name,
                OriginType=2,  # Storage zone
                RoutingFilters=["all"],
                StorageZoneId=storage_zone_id,
                TlsSecurityLevel=2,  # Modern only
                Type=0,  # Premium
                UseBackgroundUpdate=True,
                UseStaleWhileOffline=True,
                UseStaleWhileUpdating=True,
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

        update_body = UpdateStorageZone(
            Custom404FilePath="/404.html",
        )

        self.post(
            "storagezone",
            storage_zone.Id,
            body=update_body,
        )

        return storage_zone

    def enforce_ssl(
        self,
        pull_zone_id: int,
        hostname: str,
    ) -> None:
        """
        Enforce HTTPS on a pull zone hostname by redirecting HTTP requests to HTTPS.

        Args:
            pull_zone_id: ID of the pull zone.
            hostname: Hostname to enforce HTTPS on.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self.post(
            "pullzone",
            pull_zone_id,
            "setForceSSL",
            body=SetPullZoneForceSsl(
                Hostname=normalize_domain(hostname),
                ForceSSL=True,
            ),
        )

    @overload
    def get[T: BaseModel](
        self,
        *path: str,
        model: type[T],
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> T: ...

    @overload
    def get(
        self,
        *path: str,
        model: None = None,
        params: Mapping[str, str] | None = None,
        timeout: float = 3,
    ) -> None: ...

    def get[T: BaseModel](
        self,
        *path: str,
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

        for pull_zone in self._search_pull_zones(domain):
            for hostname in pull_zone.Hostnames or []:
                if hostname.Value and normalize_domain(hostname.Value) == domain:
                    return pull_zone

        return None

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

        for pull_zone in self._search_pull_zones(name):
            if pull_zone.Name == name:
                return pull_zone

        return None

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

    def redirect_hostname(
        self,
        pull_zone_id: int,
        hostname: str,
        destination: str,
        *,
        except_acme_challenges: bool = False,
    ) -> None:
        """
        Permanently redirect a pull zone hostname's requests to another hostname.

        The redirect is to HTTPS, and keeps the request's path and query string.

        Args:
            pull_zone_id: ID of the pull zone.
            hostname: Hostname to redirect from.
            destination: Hostname to redirect to.
            except_acme_challenges: Don't redirect requests for ACME challenges, so
                bunny.net can still renew the hostname's certificate.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        destination = normalize_domain(destination)
        hostname = normalize_domain(hostname)

        triggers = [
            PullZoneEdgeRuleTrigger(
                PatternMatches=[f"*://{hostname}/*"],
                PatternMatchingType=0,  # Any
                Type=0,  # URL
            ),
        ]

        if except_acme_challenges:
            triggers.append(
                PullZoneEdgeRuleTrigger(
                    PatternMatches=[f"*://{hostname}/.well-known/acme-challenge/*"],
                    PatternMatchingType=2,  # None
                    Type=0,  # URL
                ),
            )

        self._add_edge_rule(
            pull_zone_id,
            AddPullZoneEdgeRule(
                # bunny.net replaces {{path}} with the request's path and query string.
                ActionParameter1=f"https://{destination}" + "{{path}}",
                ActionParameter2="301",
                ActionType=1,  # Redirect
                Description=f"Redirect {hostname} to {destination}",
                Enabled=True,
                TriggerMatchingType=1,  # All
                Triggers=triggers,
            ),
        )

    def set_content_type(
        self,
        pull_zone_id: int,
        extension: str,
        content_type: str,
    ) -> None:
        """
        Set the content type of a pull zone's files with a filename extension.

        "Not found" responses keep their own content type, so a missing file's 404
        page is still served as a page.

        Args:
            pull_zone_id: ID of the pull zone.
            extension: Filename extension, without a leading dot.
            content_type: Content type to serve the files with.

        Raises:
            BunnyError: The bunny.net API failed or did something unexpected.
        """

        self._add_edge_rule(
            pull_zone_id,
            AddPullZoneEdgeRule(
                ActionParameter1="Content-Type",
                ActionParameter2=content_type,
                ActionType=5,  # Set Response Header
                Description=f"Serve .{extension} files as {content_type}",
                Enabled=True,
                TriggerMatchingType=1,  # All
                Triggers=self._extension_triggers(extension),
            ),
        )
