from pathlib import Path

from pydantic import ValidationError

from hutch.printing import render
from hutch.problems import invalid_configuration


def test_explanation__json_error(configuration_json_error: ValidationError) -> None:
    """Test that `invalid_configuration` explains a file that isn't JSON."""

    problem = invalid_configuration(
        configuration_json_error,
        Path("site.hutch.json"),
    )

    explanation = render(problem.explanation)

    expected = (
        "Hutch needs to read its configuration from site.hutch.json, but couldn't.\n"
        "\n"
        "Invalid JSON: EOF while parsing an object at line 1 column 1"
    )

    assert explanation == expected


def test_explanation__os_error() -> None:
    """Test that `invalid_configuration` explains an unreadable file."""

    problem = invalid_configuration(
        PermissionError(13, "Permission denied", "site.hutch.json"),
        Path("site.hutch.json"),
    )

    explanation = render(problem.explanation)

    expected = (
        "Hutch needs to read its configuration from site.hutch.json, but couldn't.\n"
        "\n"
        "[Errno 13] Permission denied: 'site.hutch.json'"
    )

    assert explanation == expected


def test_explanation__validation_error(
    configuration_validation_error: ValidationError,
) -> None:
    """Test that `invalid_configuration` explains each validation error on a line."""

    problem = invalid_configuration(
        configuration_validation_error,
        Path("site.hutch.json"),
    )

    explanation = render(problem.explanation)

    expected = (
        "Hutch needs to read its configuration from site.hutch.json, but couldn't.\n"
        "\n"
        "content_types > .mjs: Extensions must be lowercase letters and digits, "
        "without a leading dot\n"
        "content_types > ttf: Content types must look like type/subtype, such as "
        "font/ttf"
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `invalid_configuration` describes the resolution."""

    problem = invalid_configuration(
        PermissionError(13, "Permission denied", "site.hutch.json"),
        Path("site.hutch.json"),
    )

    resolution = render(problem.resolution)

    expected = (
        "1. Fix site.hutch.json. See https://cariad.github.io/hutch/configuration/ "
        "for help.\n"
        "2. Run Hutch again."
    )

    assert resolution == expected
