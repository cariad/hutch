from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

from friendrequest import FriendRequest
from pydantic import ValidationError
from pytest import MonkeyPatch, TempPathFactory, fixture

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
from hutch.resources import Resources
from hutch.return_code import ReturnCode
from hutch.types import Styles
from hutch.website import Website
from tests.models import make_dns_record, make_edge_rule, make_hostname


@fixture
def build_directory(working_directory: Path) -> Path:
    """
    An empty build directory, `build`, in a working directory with no `hutch.json`.

    The path is relative to the working directory, which is a temporary directory for
    the length of the test.
    """

    path = Path("build")
    path.mkdir()

    return path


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


@fixture(autouse=True)
def home_directory(
    monkeypatch: MonkeyPatch,
    tmp_path_factory: TempPathFactory,
) -> Path:
    """
    An empty temporary home directory, which is the home directory for every test.

    A configuration file in the real home directory can't be found during a test.
    """

    path = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(path))

    return path


@fixture
def missing_resources() -> Resources:
    """The pull zone and storage zone of a website that has neither yet."""

    return Resources(
        pull_zone=None,
        storage_zone=None,
    )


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
def mock_bunny_class(monkeypatch: MonkeyPatch) -> Mock:
    """A mock bunny.net API client class for the CLI to make its client with."""

    mock = Mock()
    monkeypatch.setattr("hutch.cli.Bunny", mock)

    return mock


@fixture
def mock_check_caching(monkeypatch: MonkeyPatch) -> Mock:
    """A mock `check_caching` for the CLI to call instead of the real one."""

    mock = Mock(return_value=ReturnCode.SUCCESS)
    monkeypatch.setattr("hutch.cli.check_caching", mock)

    return mock


@fixture
def mock_confirm(monkeypatch: MonkeyPatch) -> Mock:
    """A mock confirmation for `handle` to ask, which the user confirms."""

    mock = Mock(return_value=True)
    monkeypatch.setattr("hutch.handle.confirm", mock)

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
def mock_init(monkeypatch: MonkeyPatch) -> Mock:
    """A mock `init` for the CLI to call instead of the real one."""

    mock = Mock(return_value=ReturnCode.SUCCESS)
    monkeypatch.setattr("hutch.cli.init", mock)

    return mock


@fixture
def mock_print_plan(monkeypatch: MonkeyPatch) -> Mock:
    """A mock `print_plan` for `handle` to print its plan with, which prints nothing."""

    mock = Mock()
    monkeypatch.setattr("hutch.handle.print_plan", mock)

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
    """A mock `sleep` that records every wait the bunny.net API client makes."""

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
    """Storage zone 123 as bunny.net creates it for cariad.engineering, not set up."""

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
    """The settings Hutch wants for a pull zone whose origin is storage zone 123."""

    return make_pull_zone_settings(123)


@fixture
def requests(monkeypatch: MonkeyPatch) -> Iterator[FriendRequest]:
    """
    A `FriendRequest` configured for the bunny.net API.

    The bunny.net API client makes its requests through it for the length of the test,
    and every expected request must have been made by the end.
    """

    requests = FriendRequest()
    requests.expect.default_response(json={})
    requests.expect.header("AccessKey", "test-api-key")
    requests.expect.host("api.bunny.net")

    monkeypatch.setattr("hutch.bunny.connection.requests", requests)

    yield requests

    requests.assert_all_called()


@fixture
def resources(pull_zone: PullZone, storage_zone: StorageZone) -> Resources:
    """The pull zone and storage zone of a deployed cariad.engineering."""

    return Resources(
        pull_zone=pull_zone,
        storage_zone=storage_zone,
    )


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
def unreadable_directory(tmp_path: Path) -> Iterator[Path]:
    """
    A directory with an `index.html` and a subdirectory that can't be read.

    The subdirectory holds an `image.png`.
    """

    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "image.png").touch()
    (tmp_path / "index.html").touch()
    locked.chmod(0o000)

    yield tmp_path

    # Make the subdirectory readable again, so it can be deleted.
    locked.chmod(0o755)


@fixture
def unsearchable_directory(tmp_path: Path) -> Iterator[Path]:
    """
    A directory with an `image.png` and a subdirectory that can't be searched.

    The subdirectory holds a link to the `image.png`. It can be listed, so the link is
    found, but the link can't be followed.
    """

    locked = tmp_path / "locked"
    locked.mkdir()
    (tmp_path / "image.png").touch()
    (locked / "image.png").symlink_to(tmp_path / "image.png")
    locked.chmod(0o444)

    yield tmp_path

    # Make the subdirectory searchable again, so it can be deleted.
    locked.chmod(0o755)


@fixture
def unreadable_configuration_path(configuration_path: Path) -> Iterator[Path]:
    """Path to a configuration file that can't be read."""

    configuration_path.write_text("{}")
    configuration_path.chmod(0o000)

    yield configuration_path

    # Make the configuration file readable again, so it can be deleted.
    configuration_path.chmod(0o644)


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


@fixture
def working_directory(monkeypatch: MonkeyPatch, tmp_path: Path) -> Path:
    """
    A temporary working directory with no `hutch.json`.

    It's the working directory for the length of the test.
    """

    monkeypatch.chdir(tmp_path)

    return tmp_path
