from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_delete_edge_rule(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `delete_edge_rule` deletes an edge rule from a pull zone."""

    requests.expect.delete("/pullzone/456/edgerules/guid-1").with_response(status=204)

    bunny.delete_edge_rule(456, "guid-1")
