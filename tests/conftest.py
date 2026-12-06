from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

from friendrequest import FriendRequest
from pydantic import ValidationError
from pytest import MonkeyPatch, fixture

from hutch.bunny import Bunny
from hutch.configuration import Configuration
from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.models import (
    DnsRecord,
    PullZone,
    PullZoneEdgeRule,
    PullZoneSettings,
    StorageZone,
)
from hutch.opinions import make_pull_zone_settings
from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.request import Request
from hutch.return_code import ReturnCode
from hutch.types import Styles
from hutch.verb import Verb
from hutch.website import Website
from tests.models import make_dns_record, make_edge_rule, make_hostname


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
def dns_records() -> list[DnsRecord]:
    """The DNS records of a deployed cariad.engineering, in DNS zone 1."""

    return [
        make_dns_record(11, "", "cariad-engineering-20261205123456.b-cdn.net"),
        make_dns_record(12, "www", "cariad-engineering-20261205123456.b-cdn.net"),
    ]


@fixture
def edge_rules() -> list[PullZoneEdgeRule]:
    """
    The edge rules of a deployed cariad.engineering with the default configuration.

    Their IDs are `guid-1` to `guid-9`, in the order a deployment adds them.
    """

    wanted = [
        make_redirect_edge_rule(
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        make_redirect_edge_rule(
            "cariad-engineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        *make_immutable_edge_rules("css"),
        *make_immutable_edge_rules("webp"),
        *make_immutable_edge_rules("woff2"),
    ]

    return [
        make_edge_rule(edge_rule, f"guid-{index}")
        for index, edge_rule in enumerate(wanted, start=1)
    ]


@fixture
def mock_bunny(
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
) -> Mock:
    """
    A mock bunny.net API client to give canned responses to.

    Its bunny.net account is empty until a test says otherwise, and it creates
    `new_storage_zone` and `new_pull_zone`.
    """

    mock = Mock(spec=Bunny)

    mock.create_pull_zone.return_value = new_pull_zone
    mock.create_storage_zone_for_domain.return_value = new_storage_zone
    mock.get_dns_records.return_value = []
    mock.list_pull_zones.return_value = []
    mock.list_storage_zones.return_value = []

    return mock


@fixture
def mock_datetime(monkeypatch: MonkeyPatch) -> Mock:
    """A mock `datetime` for the bunny.net API client to make unique names from."""

    mock = Mock()
    monkeypatch.setattr("hutch.bunny.connection.datetime", mock)

    return mock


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
    monkeypatch.setattr("hutch.bunny.connection.requests.request", mock)

    return mock


@fixture
def mock_resolve(monkeypatch: MonkeyPatch) -> Mock:
    """A mock DNS resolver for `hutch.domains` to give canned answers to."""

    mock = Mock()
    monkeypatch.setattr("hutch.domains.resolve", mock)

    return mock


@fixture
def mock_sleep(monkeypatch: MonkeyPatch) -> Mock:
    """
    A mock `sleep` for the bunny.net API client to wait with.

    It records every wait the client makes, so no test really sleeps: waits
    between attempts at a unique name, and waits for bunny.net to know about a
    new pull zone.
    """

    mock = Mock()
    monkeypatch.setattr("hutch.bunny.connection.sleep", mock)
    monkeypatch.setattr("hutch.bunny.pull_zones.sleep", mock)

    return mock


@fixture
def new_pull_zone(pull_zone_settings: PullZoneSettings) -> PullZone:
    """Pull zone 456 as bunny.net creates it for cariad.engineering, not yet set up."""

    return PullZone(
        **pull_zone_settings.model_dump(),
        EdgeRules=[],
        Hostnames=[
            make_hostname(
                10,
                "cariad-engineering-20261205123456.b-cdn.net",
                is_system_hostname=True,
            ),
        ],
        Id=456,
        Name="cariad-engineering-20261205123456",
    )


@fixture
def new_storage_zone() -> StorageZone:
    """Storage zone 123 as bunny.net creates it for cariad.engineering, not yet set up."""

    return StorageZone(
        Custom404FilePath=None,
        Id=123,
        Name="cariad-engineering-20261205123456",
    )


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
def pull_zone(
    edge_rules: list[PullZoneEdgeRule],
    pull_zone_settings: PullZoneSettings,
) -> PullZone:
    """Pull zone 456 of a deployed cariad.engineering that needs no changes."""

    return PullZone(
        **pull_zone_settings.model_dump(),
        EdgeRules=edge_rules,
        Hostnames=[
            make_hostname(
                10,
                "cariad-engineering-20261205123456.b-cdn.net",
                is_system_hostname=True,
            ),
            make_hostname(
                20,
                "cariad.engineering",
                force_ssl=True,
                has_certificate=True,
            ),
            make_hostname(
                30,
                "www.cariad.engineering",
                has_certificate=True,
            ),
        ],
        Id=456,
        Name="cariad-engineering-20261205123456",
    )


@fixture
def pull_zone_settings() -> PullZoneSettings:
    """The settings Hutch wants a pull zone to have, with storage zone 123 as its origin."""

    return make_pull_zone_settings(123)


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
def request_preview_www() -> Request:
    """A request to preview a website at a `www` subdomain."""

    return Request(
        domain="www.cariad.engineering",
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

    monkeypatch.setattr("hutch.bunny.connection.requests", requests)

    yield requests

    requests.assert_all_called()


@fixture
def storage_zone() -> StorageZone:
    """Storage zone 123 of a deployed cariad.engineering that needs no changes."""

    return StorageZone(
        Custom404FilePath="/404.html",
        Id=123,
        Name="cariad-engineering-20261205123456",
    )


@fixture
def styles() -> Styles:
    """Styles that make their effect visible in plain text."""

    return {
        "loud": str.upper,
        "starred": lambda value: f"*{value}*",
    }


@fixture
def website() -> Website:
    """The website cariad.engineering, with its records in DNS zone 1."""

    return Website(
        dns_zone_domain="cariad.engineering",
        dns_zone_id=1,
        domain="cariad.engineering",
        redirecting_domain="www.cariad.engineering",
    )


@fixture
def website_www() -> Website:
    """The website www.cariad.engineering, with its records in DNS zone 1."""

    return Website(
        dns_zone_domain="cariad.engineering",
        dns_zone_id=1,
        domain="www.cariad.engineering",
        redirecting_domain="cariad.engineering",
    )
