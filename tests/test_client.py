from json import dumps
from unittest.mock import patch

from friendrequest import FriendRequest
from pydantic import ValidationError
from pytest import MonkeyPatch, mark, raises
from requests.exceptions import ConnectionError, InvalidHeader, Timeout

from hutch.bunny.models import AddStorageZone, DnsZone
from hutch.client import Client
from hutch.exceptions import BunnyError, NoApiKey


def test_api_key_is_read_from_environment(monkeypatch: MonkeyPatch) -> None:
    """Test that the API key is read from the environment into the headers."""

    monkeypatch.setenv(
        "BUNNY_API_KEY",
        "test-api-key",
    )

    client = Client()

    assert client.headers == {
        "AccessKey": "test-api-key",
    }


def test_missing_api_key_raises(monkeypatch: MonkeyPatch) -> None:
    """Test that a missing API key raises `NoApiKey`."""

    monkeypatch.delenv(
        "BUNNY_API_KEY",
        raising=False,
    )

    with raises(NoApiKey):
        Client()


@mark.parametrize(
    ("path", "expected"),
    [
        (
            (),
            "https://api.bunny.net/",
        ),
        (
            ("dnszone",),
            "https://api.bunny.net/dnszone",
        ),
        (
            ("dnszone", "123"),
            "https://api.bunny.net/dnszone/123",
        ),
        (
            ("/dnszone/", "/123/"),
            "https://api.bunny.net/dnszone/123",
        ),
        (
            ("dnszone/123", "records"),
            "https://api.bunny.net/dnszone/123/records",
        ),
    ],
)
def test_make_url(
    client: Client,
    path: tuple[str, ...],
    expected: str,
) -> None:
    """Test that `make_url` joins path segments into a fully-qualified URL."""

    assert client.make_url(*path) == expected


def test_get_passes_url_headers_and_params(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get` passes the URL, headers and parameters to the GET function."""

    requests.expect.get(
        "/dnszone/123",
        params={"page": "2"},
    ).with_response(
        json={
            "Domain": "example.com",
            "Id": 123,
            "Nameserver1": "kiki.bunny.net",
            "Nameserver2": "coco.bunny.net",
        },
    )

    with patch("hutch.client.requests", requests):
        client.get(
            "dnszone",
            "123",
            model=DnsZone,
            params={"page": "2"},
        )

    requests.assert_all_called()


def test_get_fits_model(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get` fits a JSON response to the model."""

    body: dict[str, bool | int | str] = {
        "Domain": "example.com",
        "Id": 123,
        "Nameserver1": "kiki.bunny.net",
        "Nameserver2": "coco.bunny.net",
        "New": True,  # Intentionally test that unknown fields are ignored.
    }

    # Intentionally test JSON deserialisation.
    requests.expect.get("/foo").with_response(body=dumps(body))

    with patch("hutch.client.requests", requests):
        response = client.get(
            "foo",
            model=DnsZone,
        )

    expected = DnsZone(
        Domain="example.com",
        Id=123,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert response == expected

    requests.assert_all_called()


@mark.parametrize(
    "body",
    [
        "{}",
        '{"Id": "abc"}',
        "[]",
    ],
)
def test_get_raises_on_misfit(
    client: Client,
    requests: FriendRequest,
    body: str,
) -> None:
    """Test that `get` raises `BunnyError` when the response doesn't fit the model."""

    requests.expect.get("/foo").with_response(body=body)

    with (
        patch("hutch.client.requests", requests),
        raises(BunnyError) as ex,
    ):
        client.get("foo", model=DnsZone)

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
    assert response.text == body
    assert response.url == "https://api.bunny.net/foo"

    requests.assert_all_called()


def test_get_raises(requests: FriendRequest, client: Client) -> None:
    """Test that `get` raises `BunnyError` when the request fails."""

    requests.expect.get("/foo").with_response(status=500)

    with (
        patch("hutch.client.requests", requests),
        raises(BunnyError) as ex,
    ):
        client.get("foo", model=DnsZone)

    expected = (
        "bunny.net responded HTTP 500 to https://api.bunny.net/foo (no explanation)"
    )

    assert str(ex.value) == expected

    response = ex.value.response

    assert response is not None
    assert response.status_code == 500
    assert response.text == ""
    assert response.url == "https://api.bunny.net/foo"

    requests.assert_all_called()


@mark.parametrize(
    "error",
    [
        ConnectionError(),
        Timeout(),
        InvalidHeader(),
    ],
)
def test_get_raises_on_request_exception(
    requests: FriendRequest,
    client: Client,
    error: Exception,
) -> None:
    """Test that `get` raises `BunnyError` when the request can't be made."""

    requests.expect.get("/foo").with_exception(error)

    with (
        patch("hutch.client.requests", requests),
        raises(BunnyError) as ex,
    ):
        client.get("foo", model=DnsZone)

    expected = f"Couldn't communicate with bunny.net: {error}"

    assert str(ex.value) == expected
    assert ex.value.__cause__ is error
    assert ex.value.response is None

    requests.assert_all_called()


def test_get_raises_with_body(requests: FriendRequest, client: Client) -> None:
    """Test that `get` puts bunny.net's description of an error in `BunnyError`."""

    requests.expect.get("/foo").with_response(
        json={"Message": "Zone not found"},
        status=404,
    )

    with (
        patch("hutch.client.requests", requests),
        raises(BunnyError) as ex,
    ):
        client.get("foo", model=DnsZone)

    expected = (
        "bunny.net responded HTTP 404 to https://api.bunny.net/foo "
        '({"Message": "Zone not found"})'
    )

    assert str(ex.value) == expected

    response = ex.value.response

    assert response is not None
    assert response.status_code == 404
    assert response.text == '{"Message": "Zone not found"}'
    assert response.url == "https://api.bunny.net/foo"

    requests.assert_all_called()


def test_get_raises_on_non_json(requests: FriendRequest, client: Client) -> None:
    """Test that `get` raises `BunnyError` when the response isn't JSON."""

    requests.expect.get("/foo").with_response(body="<html></html>")

    with (
        patch("hutch.client.requests", requests),
        raises(BunnyError) as ex,
    ):
        client.get("foo", model=DnsZone)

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

    requests.assert_all_called()


@mark.parametrize(
    "status",
    [
        301,
        302,
        307,
        308,
    ],
)
def test_get_raises_on_redirect(
    client: Client,
    requests: FriendRequest,
    status: int,
) -> None:
    """Test that `get` raises `BunnyError` rather than following a redirect."""

    requests.expect.get("/foo").with_response(status=status)

    with (
        patch("hutch.client.requests", requests),
        raises(BunnyError) as ex,
    ):
        client.get("foo", model=DnsZone)

    expected = (
        f"Refusing to follow HTTP {status} redirect from https://api.bunny.net/foo"
    )

    assert str(ex.value) == expected

    response = ex.value.response

    assert response is not None
    assert response.status_code == status
    assert response.text == ""
    assert response.url == "https://api.bunny.net/foo"

    requests.assert_all_called()


def test_post_passes_url_headers_and_body(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `post` passes the URL, headers and body to the request function."""

    requests.expect.post(
        "/dnszone",
        json={
            "Name": "example",
        },
    ).with_response(
        json={
            "Domain": "example.com",
            "Id": 123,
            "Nameserver1": "kiki.bunny.net",
            "Nameserver2": "coco.bunny.net",
        },
    )

    with patch("hutch.client.requests", requests):
        client.post(
            "dnszone",
            body=AddStorageZone(Name="example"),
            model=DnsZone,
        )

    requests.assert_all_called()


def test_post_fits_model(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `post` fits a JSON response to the model."""

    requests.expect.post("/dnszone").with_response(
        json={
            "Domain": "example.com",
            "Id": 123,
            "Nameserver1": "kiki.bunny.net",
            "Nameserver2": "coco.bunny.net",
        },
    )

    with patch("hutch.client.requests", requests):
        response = client.post(
            "dnszone",
            body=AddStorageZone(Name="example"),
            model=DnsZone,
        )

    expected = DnsZone(
        Domain="example.com",
        Id=123,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    assert response == expected

    requests.assert_all_called()


def test_post_raises(requests: FriendRequest, client: Client) -> None:
    """Test that `post` raises `BunnyError` when the request fails."""

    requests.expect.post("/foo").with_response(status=500)

    with (
        patch("hutch.client.requests", requests),
        raises(BunnyError) as ex,
    ):
        client.post("foo", model=DnsZone)

    expected = (
        "bunny.net responded HTTP 500 to https://api.bunny.net/foo (no explanation)"
    )

    assert str(ex.value) == expected

    response = ex.value.response

    assert response is not None
    assert response.status_code == 500
    assert response.text == ""
    assert response.url == "https://api.bunny.net/foo"

    requests.assert_all_called()
