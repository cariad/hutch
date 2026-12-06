from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

from friendrequest import FriendRequest
from pydantic import ValidationError
from pytest import MonkeyPatch, fixture

from hutch.bunny import Bunny
from hutch.configuration import Configuration
from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.request import Request
from hutch.return_code import ReturnCode
from hutch.types import Styles
from hutch.verb import Verb


@fixture
def bunny() -> Bunny:
    """bunny.net API client with a test API key."""

    return Bunny(api_key="test-api-key")


@fixture
def configuration_json_error() -> ValidationError:
    """The validation error raised by loading a configuration that isn't JSON."""

    try:
        Configuration.model_validate_json("{")

    except ValidationError as ex:
        return ex

    raise AssertionError("Validation unexpectedly passed")


@fixture
def configuration_path(tmp_path: Path) -> Path:
    """Path to a configuration file that doesn't exist yet."""

    return tmp_path / "hutch.json"


@fixture
def configuration_validation_error() -> ValidationError:
    """The validation error raised by loading a configuration with two mistakes."""

    try:
        Configuration.model_validate_json(
            '{"content_types": {".mjs": "text/javascript", "ttf": "font"}}',
        )

    except ValidationError as ex:
        return ex

    raise AssertionError("Validation unexpectedly passed")


@fixture
def mock_bunny() -> Mock:
    """A mock bunny.net API client to give canned responses to."""

    return Mock(spec=Bunny)


@fixture
def mock_get_nameservers(monkeypatch: MonkeyPatch) -> Mock:
    """A mock nameserver lookup for `handle` to give canned nameservers to."""

    mock = Mock()
    monkeypatch.setattr("hutch.handle.get_nameservers", mock)

    return mock


@fixture
def mock_handle(monkeypatch: MonkeyPatch) -> Mock:
    """A mock `handle` for the CLI to call instead of the real one."""

    mock = Mock()
    monkeypatch.setattr("hutch.cli.handle", mock)

    return mock


@fixture
def mock_load_config(monkeypatch: MonkeyPatch) -> Mock:
    """A mock configuration loader for `handle` that gives the default configuration."""

    mock = Mock(return_value=Configuration())
    monkeypatch.setattr("hutch.handle.load_config", mock)

    return mock


@fixture
def mock_request(monkeypatch: MonkeyPatch) -> Mock:
    """
    A mock `requests.request` for the bunny.net API client to call.

    Responds HTTP 200 with no body. Use it to check arguments that `FriendRequest`
    doesn't, like the timeout.
    """

    mock = Mock()
    mock.return_value.status_code = 200
    monkeypatch.setattr("hutch.bunny.requests.request", mock)

    return mock


@fixture
def mock_resolve(monkeypatch: MonkeyPatch) -> Mock:
    """A mock DNS resolver for `hutch.domains` to give canned answers to."""

    mock = Mock()
    monkeypatch.setattr("hutch.domains.resolve", mock)

    return mock


@fixture
def problem() -> Problem:
    """A problem that styles its domain."""

    domain = "cariad.engineering"

    return Problem(
        exit_code=ReturnCode.NO_DNS_ZONE,
        explanation=t"{domain:domain} has a problem.",
        resolution=t"Fix {domain:domain}.",
        slug=ProblemSlug.NO_DNS_ZONE,
    )


@fixture
def request_deploy() -> Request:
    """A request to deploy a website."""

    return Request(
        domain="cariad.engineering",
        verb=Verb.DEPLOY,
    )


@fixture
def request_deploy_subdomain() -> Request:
    """A request to deploy a website at a subdomain."""

    return Request(
        domain="blog.cariad.engineering",
        verb=Verb.DEPLOY,
    )


@fixture
def request_deploy_www() -> Request:
    """A request to deploy a website at a `www` subdomain."""

    return Request(
        domain="www.cariad.engineering",
        verb=Verb.DEPLOY,
    )


@fixture
def request_deploy_www_subdomain() -> Request:
    """A request to deploy a website at a `www` subdomain of a subdomain."""

    return Request(
        domain="www.blog.cariad.engineering",
        verb=Verb.DEPLOY,
    )


@fixture
def request_preview() -> Request:
    """A request to preview a website."""

    return Request(
        domain="cariad.engineering",
        verb=Verb.PREVIEW,
    )


@fixture
def request_preview_subdomain() -> Request:
    """A request to preview a website at a subdomain."""

    return Request(
        domain="blog.cariad.engineering",
        verb=Verb.PREVIEW,
    )


@fixture
def requests(monkeypatch: MonkeyPatch) -> Iterator[FriendRequest]:
    """
    A `FriendRequest` configured for the bunny.net API.

    The bunny.net API client makes its requests through it for the length of the
    test, and every expected request must have been made by the end.
    """

    requests = FriendRequest()
    requests.expect.default_response(json={})
    requests.expect.header("AccessKey", "test-api-key")
    requests.expect.host("api.bunny.net")

    monkeypatch.setattr("hutch.bunny.requests", requests)

    yield requests

    requests.assert_all_called()


@fixture
def styles() -> Styles:
    """Styles that make their effect visible in plain text."""

    return {
        "loud": str.upper,
        "starred": lambda value: f"*{value}*",
    }
