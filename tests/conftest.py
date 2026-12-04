from friendrequest import FriendRequest
from pydantic import ValidationError
from pytest import fixture

from hutch.bunny import Bunny
from hutch.models import DnsZone
from hutch.request import Request
from hutch.types import Styles
from hutch.verb import Verb


@fixture
def bunny() -> Bunny:
    """bunny.net API client with a test API key."""

    return Bunny(api_key="test-api-key")


@fixture
def request_preview() -> Request:
    """A request to preview a website."""

    return Request(
        domain="cariad.engineering",
        verb=Verb.PREVIEW,
    )


@fixture
def requests() -> FriendRequest:
    """A `FriendRequest` configured for the bunny.net API."""

    requests = FriendRequest()
    requests.expect.default_response(json={})
    requests.expect.header("AccessKey", "test-api-key")
    requests.expect.host("api.bunny.net")

    return requests


@fixture
def styles() -> Styles:
    """Styles that make their effect visible in plain text."""

    return {
        "loud": str.upper,
        "starred": lambda value: f"*{value}*",
    }


@fixture
def validation_error() -> ValidationError:
    """A `ValidationError` raised by fitting an empty body to `DnsZone`."""

    try:
        DnsZone.model_validate({})

    except ValidationError as ex:
        return ex

    raise AssertionError("Validation unexpectedly passed")
