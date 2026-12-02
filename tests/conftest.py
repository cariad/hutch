from friendrequest import FriendRequest
from pytest import fixture

from hutch.client import Client


@fixture
def client() -> Client:
    """bunny.net API client with a test API key."""

    return Client(api_key="test-api-key")


@fixture
def requests() -> FriendRequest:
    """A `FriendRequest` configured for the bunny.net API."""

    requests = FriendRequest()
    requests.expect.default_response(json={})
    requests.expect.header("AccessKey", "test-api-key")
    requests.expect.host("api.bunny.net")

    return requests
