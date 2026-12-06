from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_create_cname_record(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_cname_record` creates an unaccelerated CNAME record."""

    requests.expect.put(
        "/dnszone/1/records",
        json={
            "Accelerated": False,
            "Name": "www",
            "Type": 2,
            "Value": "cariad-engineering-20261205123456.b-cdn.net",
        },
    )

    bunny.create_cname_record(1, "www", "cariad-engineering-20261205123456.b-cdn.net")


def test_create_cname_record__domain(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `create_cname_record` sends an empty name for the domain itself."""

    requests.expect.put(
        "/dnszone/1/records",
        json={
            "Accelerated": False,
            "Name": "",
            "Type": 2,
            "Value": "cariad-engineering-20261205123456.b-cdn.net",
        },
    )

    bunny.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net")
