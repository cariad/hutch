from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.models import AddStorageZone, DnsZone, UpdateStorageZone


def test_post(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `post` passes the URL, headers and body and fits the model."""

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


def test_post_without_model_ignores_body(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `post` returns `None` without reading the body when given no model."""

    requests.expect.post("/storagezone/123").with_response(body="not json")

    response = bunny.post(
        "storagezone",
        123,
        body=UpdateStorageZone(Custom404FilePath="/404.html"),
    )

    assert response is None
