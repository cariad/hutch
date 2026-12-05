from unittest.mock import patch

from friendrequest import FriendRequest
from pytest import raises

from hutch.bunny import Bunny
from hutch.exceptions import BunnyError
from hutch.models import AddStorageZone, DnsZone, UpdateStorageZone


def test_post_passes_url_headers_and_body(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `post` passes the URL, headers and body to the request function."""

    requests.expect.post(
        "/dnszone",
        json={
            "Name": "example",
            "Region": "DE",
            "ReplicationRegions": [],
            "StorageZoneType": 0,
            "ZoneTier": 0,
        },
    ).with_response(
        json={
            "Domain": "example.com",
            "Id": 123,
            "Nameserver1": "kiki.bunny.net",
            "Nameserver2": "coco.bunny.net",
        },
    )

    with patch("hutch.bunny.requests", requests):
        bunny.post(
            "dnszone",
            body=AddStorageZone(
                Name="example",
                Region="DE",
                ReplicationRegions=[],
                StorageZoneType=0,
                ZoneTier=0,
            ),
            model=DnsZone,
        )

    requests.assert_all_called()


def test_post_fits_model(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `post` fits a JSON response to the model."""

    requests.expect.post("/dnszone").with_response(
        json={
            "Domain": "example.com",
            "Id": 123,
            "Nameserver1": "kiki.bunny.net",
            "Nameserver2": "coco.bunny.net",
        },
    )

    with patch("hutch.bunny.requests", requests):
        response = bunny.post(
            "dnszone",
            body=AddStorageZone(
                Name="example",
                Region="DE",
                ReplicationRegions=[],
                StorageZoneType=0,
                ZoneTier=0,
            ),
            model=DnsZone,
        )

    expected = DnsZone(
        Domain="example.com",
        Id=123,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert response == expected

    requests.assert_all_called()


def test_post_without_model_ignores_body(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `post` returns `None` without reading the body when given no model."""

    requests.expect.post("/storagezone/123").with_response(body="not json")

    with patch("hutch.bunny.requests", requests):
        response = bunny.post(
            "storagezone",
            123,
            body=UpdateStorageZone(Custom404FilePath="/404.html"),
        )

    assert response is None

    requests.assert_all_called()


def test_post_raises(requests: FriendRequest, bunny: Bunny) -> None:
    """Test that `post` raises `BunnyError` when the request fails."""

    requests.expect.post("/foo").with_response(status=500)

    with (
        patch("hutch.bunny.requests", requests),
        raises(BunnyError) as ex,
    ):
        bunny.post("foo", model=DnsZone)

    expected = (
        "bunny.net responded HTTP 500 to https://api.bunny.net/foo (no explanation)"
    )

    assert str(ex.value) == expected

    response = ex.value.response

    assert response is not None
    assert response.status_code == 500
    assert response.text == ""
    assert response.url == "https://api.bunny.net/foo"

    requests.assert_all_called()
