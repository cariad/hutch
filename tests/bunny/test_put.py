from friendrequest import FriendRequest

from hutch.bunny import Bunny
from hutch.models import AddDnsRecord, DnsZone


def test_put(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `put` passes the URL, headers and body and fits the model."""

    requests.expect.put(
        "/dnszone/123/records",
        json={
            "Accelerated": False,
            "Name": "www",
            "Type": 2,
            "Value": "example.b-cdn.net",
        },
    ).with_response(
        json={
            "Domain": "example.com",
            "Id": 123,
            "Nameserver1": "kiki.bunny.net",
            "Nameserver2": "coco.bunny.net",
        },
    )

    response = bunny.put(
        "dnszone",
        123,
        "records",
        body=AddDnsRecord(
            Accelerated=False,
            Name="www",
            Type=2,
            Value="example.b-cdn.net",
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


def test_put_without_model_ignores_body(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `put` returns `None` without reading the body when given no model."""

    requests.expect.put("/dnszone/123/records").with_response(body="not json")

    response = bunny.put(
        "dnszone",
        123,
        "records",
        body=AddDnsRecord(
            Accelerated=False,
            Name="www",
            Type=2,
            Value="example.b-cdn.net",
        ),
    )

    assert response is None
