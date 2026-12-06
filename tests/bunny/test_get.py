from json import dumps
from unittest.mock import Mock

from friendrequest import FriendRequest
from pydantic import ValidationError
from pytest import mark, raises
from requests.exceptions import ConnectionError, InvalidHeader, Timeout

from hutch.bunny import Bunny
from hutch.exceptions import BunnyError
from hutch.models import DnsZone


def test_get(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """
    Test that `get` makes the request and fits the response to the model.

    The URL, headers and parameters are passed to the GET function.
    """

    body: dict[str, bool | int | str] = {
        "Domain": "example.com",
        "Id": 123,
        "Nameserver1": "kiki.bunny.net",
        "Nameserver2": "coco.bunny.net",
        "New": True,  # Intentionally test that unknown fields are ignored.
    }

    # Intentionally test JSON deserialisation.
    requests.expect.get(
        "/dnszone/123",
        params={"page": "2"},
    ).with_response(body=dumps(body))

    response = bunny.get(
        "dnszone",
        "123",
        model=DnsZone,
        params={"page": "2"},
    )

    expected = DnsZone(
        Domain="example.com",
        Id=123,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert response == expected


def test_get_raises_on_misfit(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get` raises `BunnyError` when the response doesn't fit the model."""

    requests.expect.get("/foo").with_response(body="{}")

    with raises(BunnyError) as ex:
        bunny.get("foo", model=DnsZone)

    cause = ex.value.__cause__

    expected = (
        "bunny.net responded to https://api.bunny.net/foo with a body that doesn't fit "
        f"DnsZone: {cause}"
    )

    assert isinstance(cause, ValidationError)
    assert str(ex.value) == expected

    response = ex.value.response

    assert response is not None
    assert response.status_code == 200
    assert response.text == "{}"
    assert response.url == "https://api.bunny.net/foo"


@mark.parametrize(
    ("body", "expected", "status"),
    [
        (
            "",
            "Refusing to follow HTTP 301 redirect from https://api.bunny.net/foo",
            301,
        ),
        (
            '{"Message": "Zone not found"}',
            (
                "bunny.net responded HTTP 404 to https://api.bunny.net/foo "
                '({"Message": "Zone not found"})'
            ),
            404,
        ),
        (
            "",
            (
                "bunny.net responded HTTP 500 to https://api.bunny.net/foo "
                "(no explanation)"
            ),
            500,
        ),
    ],
)
def test_get_raises_on_status(
    body: str,
    bunny: Bunny,
    expected: str,
    requests: FriendRequest,
    status: int,
) -> None:
    """Test that `get` raises `BunnyError` on a redirect or an error status."""

    requests.expect.get("/foo").with_response(
        body=body,
        status=status,
    )

    with raises(BunnyError) as ex:
        bunny.get("foo", model=DnsZone)

    assert str(ex.value) == expected
    assert ex.value.__cause__ is None

    response = ex.value.response

    assert response is not None
    assert response.status_code == status
    assert response.text == body
    assert response.url == "https://api.bunny.net/foo"


@mark.parametrize(
    "error",
    [
        ConnectionError(),
        Timeout(),
        InvalidHeader(),
    ],
)
def test_get_raises_on_request_exception(
    bunny: Bunny,
    error: Exception,
    requests: FriendRequest,
) -> None:
    """Test that `get` raises `BunnyError` when the request can't be made."""

    requests.expect.get("/foo").with_exception(error)

    with raises(BunnyError) as ex:
        bunny.get("foo", model=DnsZone)

    expected = f"Couldn't communicate with bunny.net: {error}"

    assert str(ex.value) == expected
    assert ex.value.__cause__ is error
    assert ex.value.response is None


def test_get_raises_on_non_json(bunny: Bunny, requests: FriendRequest) -> None:
    """Test that `get` raises `BunnyError` when the response isn't JSON."""

    requests.expect.get("/foo").with_response(body="<html></html>")

    with raises(BunnyError) as ex:
        bunny.get("foo", model=DnsZone)

    expected = (
        "bunny.net responded to https://api.bunny.net/foo with a body that isn't "
        "JSON: Expecting value: line 1 column 1 (char 0)"
    )

    assert str(ex.value) == expected

    response = ex.value.response

    assert response is not None
    assert response.status_code == 200
    assert response.text == "<html></html>"
    assert response.url == "https://api.bunny.net/foo"


def test_get_without_model_ignores_body(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `get` returns `None` without reading the body when given no model."""

    requests.expect.get(
        "/pullzone/loadFreeCertificate",
        params={"hostname": "cariad.engineering"},
    ).with_response(body="not json")

    response = bunny.get(
        "pullzone",
        "loadFreeCertificate",
        params={"hostname": "cariad.engineering"},
    )

    assert response is None


def test_get_timeout(
    bunny: Bunny,
    mock_request: Mock,
) -> None:
    """Test that `get` waits 3 seconds for a response by default."""

    bunny.get("foo")

    assert mock_request.call_args.kwargs["timeout"] == 3
