from friendrequest import FriendRequest
from pydantic import ValidationError
from pytest import fixture

from hutch.client import Client
from hutch.models import DnsZone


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


@fixture
def validation_error() -> ValidationError:
    """A `ValidationError` raised by fitting an empty body to `DnsZone`."""

    try:
        DnsZone.model_validate({})

    except ValidationError as ex:
        return ex

    raise AssertionError("Validation unexpectedly passed")
