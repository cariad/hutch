from json import dumps
from unittest.mock import patch

from friendrequest import FriendRequest
from pytest import MonkeyPatch, mark, raises
from requests import HTTPError

from hutch.client import Client
from hutch.exceptions import NoApiKey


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
    )

    with patch("hutch.client.requests", requests):
        client.get(
            "dnszone",
            "123",
            params={"page": "2"},
        )


def test_get_parses_json(
    client: Client,
    requests: FriendRequest,
) -> None:
    """Test that `get` parses a JSON response."""

    body = {"Id": 123}

    # Intentionally test JSON deserialisation.
    requests.expect.get("/foo").with_response(body=dumps(body))

    with patch("hutch.client.requests", requests):
        response = client.get("foo")

    assert response == body


def test_get_raises(requests: FriendRequest, client: Client) -> None:
    """Test that `get` raises `HTTPError` when the request fails."""

    requests.expect.get("/foo").with_response(status=500)

    with (
        patch("hutch.client.requests", requests),
        raises(HTTPError) as ex,
    ):
        client.get("foo")

    assert ex.value.response is not None
    assert ex.value.response.raw.status == 500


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
    """Test that `get` raises `HTTPError` rather than following a redirect."""

    requests.expect.get("/foo").with_response(status=status)

    with (
        patch("hutch.client.requests", requests),
        raises(HTTPError) as ex,
    ):
        client.get("foo")

    assert ex.value.response is not None
    assert ex.value.response.status_code == status
