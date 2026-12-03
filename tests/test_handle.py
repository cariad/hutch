from pytest import MonkeyPatch

from hutch.handle import handle
from hutch.request import Request
from hutch.verb import Verb


def test_handle_accepts_request(monkeypatch: MonkeyPatch) -> None:
    """Test that a request can be handled."""

    monkeypatch.setenv(
        "BUNNY_API_KEY",
        "test-api-key",
    )

    request = Request(
        verb=Verb.PREVIEW,
        domain="cariad.engineering",
    )

    handle(request)
