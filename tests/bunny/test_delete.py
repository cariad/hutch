from unittest.mock import Mock

from friendrequest import FriendRequest
from pytest import raises

from hutch.bunny import Bunny
from hutch.exceptions import BunnyError


def test_delete(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `delete` makes the request without reading the response's body."""

    requests.expect.delete("/dnszone/1/records/11").with_response(body="not json")

    bunny.delete("dnszone", 1, "records", 11)


def test_delete__raises(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `delete` raises `BunnyError` on an error status."""

    requests.expect.delete("/dnszone/1/records/11").with_response(
        body='{"Message": "Record not found"}',
        status=404,
    )

    with raises(BunnyError) as ex:
        bunny.delete("dnszone", 1, "records", 11)

    expected = (
        "bunny.net responded HTTP 404 to https://api.bunny.net/dnszone/1/records/11 "
        '({"Message": "Record not found"})'
    )

    assert str(ex.value) == expected


def test_delete__timeout(
    bunny: Bunny,
    mock_request: Mock,
) -> None:
    """Test that `delete` waits 3 seconds for a response."""

    bunny.delete("foo")

    assert mock_request.call_args.kwargs["timeout"] == 3
