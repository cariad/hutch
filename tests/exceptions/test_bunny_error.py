from pickle import dumps, loads

from pytest import mark
from requests import ConnectionError, JSONDecodeError, Response

from hutch.exceptions import BunnyError
from tests.errors import make_validation_error
from tests.responses import make_response


@mark.parametrize(
    ("response", "expected"),
    [
        (
            None,
            None,
        ),
        (
            make_response(400),
            None,
        ),
        (
            make_response(400, "[]"),
            None,
        ),
        (
            make_response(400, "{}"),
            None,
        ),
        (
            make_response(400, '{"ErrorKey": 1}'),
            None,
        ),
        (
            make_response(400, '{"ErrorKey": "storagezone.name_taken"}'),
            "storagezone.name_taken",
        ),
    ],
)
def test_error_key(
    response: Response | None,
    expected: str | None,
) -> None:
    """Test that `BunnyError` reads bunny.net's error key from its response."""

    error = BunnyError(response=response)

    assert error.error_key == expected


def test_response_is_public() -> None:
    """Test that `BunnyError` exposes its response."""

    expected = make_response(500)
    error = BunnyError(response=expected)
    assert error.response is expected


def test_message_on_misfit() -> None:
    """Test that `BunnyError` describes a body that doesn't fit the model."""

    validation_error = make_validation_error()

    expected = (
        "bunny.net responded to https://api.bunny.net/foo with a body that doesn't "
        f"fit DnsZone: {validation_error}"
    )

    error = BunnyError(
        cause=validation_error,
        response=make_response(200, "{}"),
    )

    assert str(error) == expected


@mark.parametrize(
    ("response", "cause", "expected"),
    [
        (
            None,
            None,
            "Couldn't communicate with bunny.net",
        ),
        (
            None,
            ConnectionError("Connection refused"),
            "Couldn't communicate with bunny.net: Connection refused",
        ),
        (
            make_response(301),
            None,
            "Refusing to follow HTTP 301 redirect from https://api.bunny.net/foo",
        ),
        (
            make_response(500),
            None,
            (
                "bunny.net responded HTTP 500 to https://api.bunny.net/foo "
                "(no explanation)"
            ),
        ),
        (
            # Response bodies containing `%` aren't formatted again.
            make_response(404, "100% missing"),
            None,
            (
                "bunny.net responded HTTP 404 to https://api.bunny.net/foo "
                "(100% missing)"
            ),
        ),
        (
            make_response(200, "<html></html>"),
            JSONDecodeError("Expecting value", "<html></html>", 0),
            (
                "bunny.net responded to https://api.bunny.net/foo with a body that "
                "isn't JSON: Expecting value: line 1 column 1 (char 0)"
            ),
        ),
        (
            make_response(200),
            None,
            "bunny.net responded unexpectedly to https://api.bunny.net/foo",
        ),
        (
            make_response(200),
            ValueError("Page 2 of 1"),
            (
                "bunny.net responded unexpectedly to https://api.bunny.net/foo: "
                "Page 2 of 1"
            ),
        ),
    ],
)
def test_message(
    response: Response | None,
    cause: Exception | None,
    expected: str,
) -> None:
    """Test that `BunnyError` describes what went wrong."""

    error = BunnyError(
        cause=cause,
        response=response,
    )

    assert str(error) == expected


@mark.parametrize(
    ("cause", "expected"),
    [
        (
            None,
            "Pull zone not found",
        ),
        (
            ConnectionError("Connection refused"),
            "Pull zone not found: Connection refused",
        ),
    ],
)
def test_message_given(
    cause: Exception | None,
    expected: str,
) -> None:
    """Test that `BunnyError` uses a given message."""

    error = BunnyError(
        cause=cause,
        message="Pull zone not found",
    )

    assert str(error) == expected


def test_message_given_with_response() -> None:
    """Test that `BunnyError` prefers a given message to describing a response."""

    error = BunnyError(
        message="Pull zone not found",
        response=make_response(500),
    )

    assert str(error) == "Pull zone not found"


def test_pickle_with_message() -> None:
    """Test that `BunnyError` with a given message survives pickling."""

    error = BunnyError(message="Pull zone not found")
    unpickled = loads(dumps(error))

    assert str(unpickled) == "Pull zone not found"


@mark.parametrize(
    "cause",
    [
        None,
        ConnectionError("Connection refused"),
    ],
)
def test_pickle_without_response(cause: Exception | None) -> None:
    """Test that `BunnyError` without a response survives pickling."""

    error = BunnyError(cause=cause)
    unpickled = loads(dumps(error))
    expected = str(error)

    assert str(unpickled) == expected
    assert unpickled.response is None


@mark.parametrize(
    ("response", "cause"),
    [
        (
            make_response(500, "Zone not found"),
            None,
        ),
        (
            make_response(200, "<html></html>"),
            JSONDecodeError("Expecting value", "<html></html>", 0),
        ),
        (
            make_response(200, "{}"),
            make_validation_error(),
        ),
    ],
)
def test_pickle_with_response(response: Response, cause: Exception | None) -> None:
    """Test that `BunnyError` with a response survives pickling."""

    error = BunnyError(
        cause=cause,
        response=response,
    )

    unpickled = loads(dumps(error))
    expected = str(error)

    assert str(unpickled) == expected
    assert unpickled.response.status_code == response.status_code
    assert unpickled.response.text == response.text
    assert unpickled.response.url == response.url
