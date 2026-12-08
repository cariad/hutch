from pathlib import Path

from pytest import raises

from hutch.configuration import initialize_configuration


def test_initialize_configuration(configuration_path: Path) -> None:
    """Test that `initialize_configuration` writes the defaults."""

    initialize_configuration(configuration_path)

    content = configuration_path.read_text()

    expected = (
        "{\n"
        '  "content_types": {\n'
        '    "webmanifest": "application/manifest+json"\n'
        "  },\n"
        '  "immutable": [\n'
        '    "css",\n'
        '    "webp",\n'
        '    "woff2"\n'
        "  ],\n"
        '  "mutable": [\n'
        '    "html",\n'
        '    "ico",\n'
        '    "xml"\n'
        "  ]\n"
        "}\n"
    )

    assert content == expected


def test_initialize_configuration__exists(configuration_path: Path) -> None:
    """Test that `initialize_configuration` doesn't overwrite an existing file."""

    configuration_path.write_text("{}")

    with raises(FileExistsError):
        initialize_configuration(configuration_path)

    assert configuration_path.read_text() == "{}"
