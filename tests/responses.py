from io import BytesIO
from typing import Any

from friendrequest import FriendRequest
from friendrequest.expectations import CallExpectations
from requests import Response


def expect_add_pull_zone(
    requests: FriendRequest,
    name: str,
) -> CallExpectations:
    """
    Expect a request to add a pull zone with storage zone 123 as its origin.

    Args:
        requests: `FriendRequest` to set the expectation on.
        name: Expected pull zone name.

    Returns:
        The call's expectations, to describe the response with.
    """

    return requests.expect.post(
        "/pullzone",
        json={
            **make_pull_zone_settings(),
            "Name": name,
        },
    )


def expect_add_storage_zone(
    requests: FriendRequest,
    name: str,
) -> CallExpectations:
    """
    Expect a request to add a storage zone.

    Args:
        requests: `FriendRequest` to set the expectation on.
        name: Expected storage zone name.

    Returns:
        The call's expectations, to describe the response with.
    """

    return requests.expect.post(
        "/storagezone",
        json={
            "Name": name,
            "Region": "DE",
            "ReplicationRegions": [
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
            "StorageZoneType": 0,
            "ZoneTier": 1,
        },
    )


def expect_dns_zone_page(
    requests: FriendRequest,
    page: int,
    items: list[dict[str, Any]] | None,
    has_more_items: bool = False,
    search: str = "cariad.engineering",
) -> None:
    """
    Expect a request for a page of DNS zones.

    Args:
        requests: `FriendRequest` to set the expectation on.
        page: Expected page number.
        items: DNS zones to respond with.
        has_more_items: Whether to respond that more pages follow.
        search: Expected search term.
    """

    requests.expect.get(
        "/dnszone",
        params={
            "page": str(page),
            "search": search,
        },
    ).with_response(
        json={
            "CurrentPage": page,
            "HasMoreItems": has_more_items,
            "Items": items,
        },
    )


def expect_pull_zone_page(
    requests: FriendRequest,
    page: int,
    items: list[dict[str, Any]] | None,
    has_more_items: bool = False,
    search: str | None = "cariad.engineering",
) -> None:
    """
    Expect a request for a page of pull zones.

    Args:
        requests: `FriendRequest` to set the expectation on.
        page: Expected page number.
        items: Pull zones to respond with.
        has_more_items: Whether to respond that more pages follow.
        search: Expected search term, or `None` to expect no search.
    """

    params = {
        "page": str(page),
    }

    if search is not None:
        params["search"] = search

    requests.expect.get(
        "/pullzone",
        params=params,
    ).with_response(
        json={
            "CurrentPage": page,
            "HasMoreItems": has_more_items,
            "Items": items,
        },
    )


def expect_storage_zone_name_taken(
    requests: FriendRequest,
    name: str,
) -> None:
    """
    Expect a request to add a storage zone whose name is already taken.

    Args:
        requests: `FriendRequest` to set the expectation on.
        name: Expected storage zone name.
    """

    expect_add_storage_zone(requests, name).with_response(
        json={
            "ErrorKey": "storagezone.name_taken",
        },
        status=400,
    )


def make_dns_record(
    dns_record_id: int,
    name: str | None,
    value: str | None,
) -> dict[str, Any]:
    """
    Make an enabled, unaccelerated CNAME record as the bunny.net API describes it.

    Args:
        dns_record_id: DNS record ID.
        name: Record name, relative to the DNS zone's domain.
        value: Record value.

    Returns:
        DNS record.
    """

    return {
        "Accelerated": False,
        "Disabled": False,
        "Id": dns_record_id,
        "Name": name,
        "Type": 2,
        "Value": value,
    }


def make_dns_zone(
    dns_zone_id: int,
    domain: str | None,
) -> dict[str, Any]:
    """
    Make a DNS zone as the bunny.net API describes it.

    Its nameservers are kiki.bunny.net and coco.bunny.net.

    Args:
        dns_zone_id: DNS zone ID.
        domain: Domain name.

    Returns:
        DNS zone.
    """

    return {
        "Domain": domain,
        "Id": dns_zone_id,
        "Nameserver1": "kiki.bunny.net",
        "Nameserver2": "coco.bunny.net",
    }


def make_pull_zone(
    hostname: str | None,
    hostname_id: int,
    name: str | None,
    pull_zone_id: int,
) -> dict[str, Any]:
    """
    Make a pull zone with one hostname as the bunny.net API describes it.

    The pull zone has Hutch's settings and storage zone 123 as its origin, and no edge
    rules. Its hostname is a custom one, without a certificate, that doesn't redirect
    HTTP requests to HTTPS.

    Args:
        hostname: Hostname.
        hostname_id: Hostname ID.
        name: Name.
        pull_zone_id: Pull zone ID.

    Returns:
        Pull zone.
    """

    return {
        **make_pull_zone_settings(),
        "EdgeRules": [],
        "Hostnames": [
            {
                "ForceSSL": False,
                "HasCertificate": False,
                "Id": hostname_id,
                "IsSystemHostname": False,
                "Value": hostname,
            },
        ],
        "Id": pull_zone_id,
        "Name": name,
    }


def make_pull_zone_settings() -> dict[str, Any]:
    """
    Make Hutch's pull zone settings as the bunny.net API describes them.

    Returns:
        Pull zone settings, with storage zone 123 as the origin.
    """

    return {
        "CacheControlMaxAgeOverride": 300,
        "CacheControlPublicMaxAgeOverride": 0,
        "CacheErrorResponses": False,
        "EnableGeoZoneAF": True,
        "EnableGeoZoneASIA": True,
        "EnableGeoZoneEU": True,
        "EnableGeoZoneSA": True,
        "EnableGeoZoneUS": True,
        "OriginType": 2,
        "RoutingFilters": ["all"],
        "StorageZoneId": 123,
        "TlsSecurityLevel": 2,
        "Type": 0,
        "UseBackgroundUpdate": True,
        "UseStaleWhileOffline": True,
        "UseStaleWhileUpdating": True,
    }


def make_response(
    status: int,
    body: str = "",
) -> Response:
    """
    Make a response.

    Args:
        status: HTTP status code.
        body: Body.

    Returns:
        Response.
    """

    response = Response()

    response.raw = BytesIO(body.encode())
    response.status_code = status
    response.url = "https://api.bunny.net/foo"

    return response


def make_storage_zone(
    storage_zone_id: int,
    name: str | None,
    custom_404_file_path: str | None = None,
) -> dict[str, Any]:
    """
    Make a storage zone as the bunny.net API describes it.

    Args:
        storage_zone_id: Storage zone ID.
        name: Name.
        custom_404_file_path: Path to a custom 404 page.

    Returns:
        Storage zone.
    """

    return {
        "Custom404FilePath": custom_404_file_path,
        "Id": storage_zone_id,
        "Name": name,
    }
