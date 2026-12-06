from pathlib import Path

from pydantic import ValidationError
from pytest import mark, raises

from hutch.configuration import Configuration, load_configuration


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


def test_load_configuration(configuration_path: Path) -> None:
    """Test that `load_configuration` loads content types."""

    configuration_path.write_text(
        '{"content_types": {"mjs": "text/javascript; charset=utf-8"}}',
    )

    configuration = load_configuration(configuration_path)

    expected = Configuration(
        content_types={
            "mjs": "text/javascript; charset=utf-8",
        },
    )

    assert configuration == expected


def test_load_configuration__empty_object(configuration_path: Path) -> None:
    """Test that `load_configuration` gives the default for an empty object."""

    configuration_path.write_text("{}")

    configuration = load_configuration(configuration_path)
    expected = Configuration()

    assert configuration == expected


def test_load_configuration__extra_key(configuration_path: Path) -> None:
    """Test that `load_configuration` fails when the file has an unknown key."""

    configuration_path.write_text('{"content_type": {}}')

    with raises(ValidationError):
        load_configuration(configuration_path)


@mark.parametrize(
    "content_type",
    [
        "",
        "font",
        "font /ttf",
        "font/",
        "font/ttf/extra",
    ],
)
def test_load_configuration__invalid_content_type(
    configuration_path: Path,
    content_type: str,
) -> None:
    """Test that `load_configuration` fails when a content type isn't type/subtype."""

    configuration_path.write_text(
        f'{{"content_types": {{"ttf": "{content_type}"}}}}',
    )

    with raises(ValidationError):
        load_configuration(configuration_path)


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
def test_load_configuration__invalid_extension(
    configuration_path: Path,
    extension: str,
) -> None:
    """Test that `load_configuration` fails when an extension isn't lowercase."""

    configuration_path.write_text(
        f'{{"content_types": {{"{extension}": "font/ttf"}}}}',
    )

    with raises(ValidationError):
        load_configuration(configuration_path)


def test_load_configuration__invalid_json(configuration_path: Path) -> None:
    """Test that `load_configuration` fails when the file isn't JSON."""

    configuration_path.write_text("{")

    with raises(ValidationError):
        load_configuration(configuration_path)


def test_load_configuration__missing(configuration_path: Path) -> None:
    """Test that `load_configuration` gives the default without a file."""

    configuration = load_configuration(configuration_path)
    expected = Configuration()

    assert configuration == expected


def test_load_configuration__not_utf_8(configuration_path: Path) -> None:
    """Test that `load_configuration` fails when the file isn't UTF-8."""

    configuration_path.write_text('{"content_types": {}}', encoding="utf-16")

    with raises(ValidationError):
        load_configuration(configuration_path)


def test_load_configuration__unreadable(tmp_path: Path) -> None:
    """Test that `load_configuration` fails when the path can't be read as a file."""

    with raises(IsADirectoryError):
        load_configuration(tmp_path)
