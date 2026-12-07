from json import dumps
from pathlib import Path

from pydantic import ValidationError
from pytest import mark, raises

from hutch.configuration import Configuration, is_extension, load_config


def test_default_maximum_edge_rules() -> None:
    """Test that a pull zone is allowed bunny.net's default limit of 50 edge rules."""

    configuration = Configuration()

    assert configuration.maximum_edge_rules == 50


def test_get_content_types() -> None:
    """Test that `get_content_types` gives Hutch's default content types."""

    configuration = Configuration()
    content_types = configuration.get_content_types()

    expected = {
        "webmanifest": "application/manifest+json",
    }

    assert content_types == expected


def test_get_content_types__added() -> None:
    """Test that `get_content_types` adds configured content types, in order."""

    configuration = Configuration(
        content_types={
            "ttf": "font/ttf",
            "mjs": "text/javascript",
        },
    )

    content_types = list(configuration.get_content_types().items())

    expected = [
        ("mjs", "text/javascript"),
        ("ttf", "font/ttf"),
        ("webmanifest", "application/manifest+json"),
    ]

    assert content_types == expected


def test_get_content_types__overridden() -> None:
    """Test that `get_content_types` lets configured content types win."""

    configuration = Configuration(
        content_types={
            "webmanifest": "application/json",
        },
    )

    content_types = configuration.get_content_types()

    expected = {
        "webmanifest": "application/json",
    }

    assert content_types == expected


def test_get_immutable() -> None:
    """Test that `get_immutable` gives Hutch's default extensions."""

    configuration = Configuration()
    extensions = configuration.get_immutable()

    assert extensions == [
        "css",
        "webp",
        "woff2",
    ]


def test_get_immutable__added() -> None:
    """Test that `get_immutable` adds configured extensions, in order."""

    configuration = Configuration(
        immutable={
            "svg",
            "avif",
        },
    )

    extensions = configuration.get_immutable()

    expected = [
        "avif",
        "css",
        "svg",
        "webp",
        "woff2",
    ]

    assert extensions == expected


def test_get_immutable__default_added() -> None:
    """Test that `get_immutable` lists a configured default extension once."""

    configuration = Configuration(
        immutable={
            "css",
        },
    )

    extensions = configuration.get_immutable()

    assert extensions == [
        "css",
        "webp",
        "woff2",
    ]


@mark.parametrize(
    "value",
    [
        "",
        ".css",
        "c++",
        "café",
        "CSS",
        "html~",
        "tar.gz",
    ],
)
def test_is_extension__invalid(value: str) -> None:
    """Test that `is_extension` rejects anything but lowercase letters and digits."""

    assert not is_extension(value)


@mark.parametrize(
    "value",
    [
        "css",
        "mp4",
        "woff2",
    ],
)
def test_is_extension__valid(value: str) -> None:
    """Test that `is_extension` accepts lowercase letters and digits."""

    assert is_extension(value)


def test_load_config(configuration_path: Path) -> None:
    """Test that `load_config` loads content types."""

    configuration_path.write_text(
        '{"content_types": {"mjs": "text/javascript; charset=utf-8"}}',
    )

    configuration = load_config(configuration_path)

    expected = Configuration(
        content_types={
            "mjs": "text/javascript; charset=utf-8",
        },
    )

    assert configuration == expected


def test_load_config__empty_object(configuration_path: Path) -> None:
    """Test that `load_config` gives the default for an empty object."""

    configuration_path.write_text("{}")

    configuration = load_config(configuration_path)
    expected = Configuration()

    assert configuration == expected


def test_load_config__extra_key(configuration_path: Path) -> None:
    """Test that `load_config` fails when the file has an unknown key."""

    configuration_path.write_text('{"content_type": {}}')

    with raises(ValidationError):
        load_config(configuration_path)


def test_load_config__immutable(configuration_path: Path) -> None:
    """Test that `load_config` loads the extensions of immutable files."""

    configuration_path.write_text('{"immutable": ["svg", "avif", "svg"]}')

    configuration = load_config(configuration_path)

    expected = Configuration(
        immutable={
            "avif",
            "svg",
        },
    )

    assert configuration == expected


@mark.parametrize(
    "extension",
    [
        "",
        "*.css",
        ".css",
        "CSS",
        "tar.gz",
    ],
)
def test_load_config__immutable_invalid_extension(
    configuration_path: Path,
    extension: str,
) -> None:
    """Test that `load_config` fails when an immutable extension isn't lowercase."""

    configuration_path.write_text(dumps({"immutable": [extension]}))

    with raises(ValidationError):
        load_config(configuration_path)


def test_load_config__immutable_not_list(configuration_path: Path) -> None:
    """Test that `load_config` fails when the immutable extensions aren't a list."""

    configuration_path.write_text('{"immutable": "css"}')

    with raises(ValidationError):
        load_config(configuration_path)


@mark.parametrize(
    "content_type",
    [
        "",
        "f@nt/ttf",
        "font",
        "font /ttf",
        "font/",
        "font/(ttf)",
        "font/ttf/extra",
    ],
)
def test_load_config__invalid_content_type(
    configuration_path: Path,
    content_type: str,
) -> None:
    """Test that `load_config` fails when a content type isn't type/subtype."""

    configuration_path.write_text(
        f'{{"content_types": {{"ttf": "{content_type}"}}}}',
    )

    with raises(ValidationError):
        load_config(configuration_path)


@mark.parametrize(
    "content_type",
    [
        "font/t\x00tf",
        "font/ttf\r\n; charset=utf-8",
        "font/ttf; charset=utf-8\n",
        "font/ttf; charset=utf\x7f-8",
    ],
)
def test_load_config__content_type_control_characters(
    configuration_path: Path,
    content_type: str,
) -> None:
    """Test that `load_config` fails when a content type has control characters."""

    configuration_path.write_text(dumps({"content_types": {"ttf": content_type}}))

    with raises(ValidationError, match="must not contain control characters"):
        load_config(configuration_path)


@mark.parametrize(
    "content_type",
    [
        "font/ttf;\tcharset=utf-8",
        "font/ttf\t; charset=utf-8",
    ],
)
def test_load_config__content_type_tabs(
    configuration_path: Path,
    content_type: str,
) -> None:
    """Test that `load_config` allows tabs around content type parameters."""

    configuration_path.write_text(dumps({"content_types": {"ttf": content_type}}))

    configuration = load_config(configuration_path)

    expected = Configuration(content_types={"ttf": content_type})
    assert configuration == expected


@mark.parametrize(
    "extension",
    [
        "",
        "*.ttf",
        ".ttf",
        "TTF",
        "tar.gz",
    ],
)
def test_load_config__invalid_extension(
    configuration_path: Path,
    extension: str,
) -> None:
    """Test that `load_config` fails when an extension isn't lowercase."""

    configuration_path.write_text(
        f'{{"content_types": {{"{extension}": "font/ttf"}}}}',
    )

    with raises(ValidationError):
        load_config(configuration_path)


def test_load_config__invalid_json(configuration_path: Path) -> None:
    """Test that `load_config` fails when the file isn't JSON."""

    configuration_path.write_text("{")

    with raises(ValidationError):
        load_config(configuration_path)


def test_load_config__maximum_edge_rules(configuration_path: Path) -> None:
    """Test that `load_config` loads the most edge rules a pull zone is allowed."""

    configuration_path.write_text('{"maximum_edge_rules": 100}')

    configuration = load_config(configuration_path)
    expected = Configuration(maximum_edge_rules=100)

    assert configuration == expected


@mark.parametrize(
    "maximum_edge_rules",
    [
        "-1",
        "0",
        "1.5",
    ],
)
def test_load_config__maximum_edge_rules_invalid(
    configuration_path: Path,
    maximum_edge_rules: str,
) -> None:
    """Test that `load_config` fails when the most edge rules isn't a positive integer."""

    configuration_path.write_text(f'{{"maximum_edge_rules": {maximum_edge_rules}}}')

    with raises(ValidationError):
        load_config(configuration_path)


def test_load_config__missing(configuration_path: Path) -> None:
    """Test that `load_config` gives the default without a file."""

    configuration = load_config(configuration_path)
    expected = Configuration()

    assert configuration == expected


def test_load_config__not_utf_8(configuration_path: Path) -> None:
    """Test that `load_config` fails when the file isn't UTF-8."""

    configuration_path.write_text('{"content_types": {}}', encoding="utf-16")

    with raises(ValidationError):
        load_config(configuration_path)


def test_load_config__unreadable(tmp_path: Path) -> None:
    """Test that `load_config` fails when the path can't be read as a file."""

    with raises(IsADirectoryError):
        load_config(tmp_path)
