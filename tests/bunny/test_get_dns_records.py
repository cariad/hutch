from typing import Any

from friendrequest import FriendRequest
from pytest import mark, param

from hutch.bunny import Bunny
from hutch.models import DnsRecord
from tests.responses import make_dns_record


def test_get_dns_records(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_records` gets a DNS zone's records."""

    apex = make_dns_record(11, "", "cariad-engineering-20261205123456.b-cdn.net")
    www = make_dns_record(12, "www", "cariad-engineering-20261205123456.b-cdn.net")

    requests.expect.get("/dnszone/1").with_response(
        json={
            "Domain": "cariad.engineering",
            "Id": 1,
            "Records": [
                apex,
                www,
            ],
        },
    )

    dns_records = bunny.get_dns_records(1)

    expected = [
        DnsRecord.model_validate(apex),
        DnsRecord.model_validate(www),
    ]

    assert dns_records == expected


@mark.parametrize(
    "records",
    [
        param([], id="empty"),
        param(None, id="null"),
    ],
)
def test_get_dns_records__no_records(
    bunny: Bunny,
    records: list[dict[str, Any]] | None,
    requests: FriendRequest,
) -> None:
    """Test that `get_dns_records` gets no records from an empty or null list."""

    requests.expect.get("/dnszone/1").with_response(
        json={
            "Records": records,
        },
    )

    dns_records = bunny.get_dns_records(1)

    assert dns_records == []
