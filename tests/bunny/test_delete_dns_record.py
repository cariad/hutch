from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_delete_dns_record(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `delete_dns_record` deletes a DNS record from a DNS zone."""

    requests.expect.delete("/dnszone/1/records/11").with_response(status=204)

    bunny.delete_dns_record(1, 11)
