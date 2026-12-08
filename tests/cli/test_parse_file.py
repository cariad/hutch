from argparse import ArgumentTypeError
from pathlib import Path

from pytest import raises

from hutch.cli import parse_file


def test_parse_file(configuration_path: Path) -> None:
    """Test that `parse_file` gives a file's path."""

    configuration_path.write_text("{}")

    parsed = parse_file(str(configuration_path))

    assert parsed == configuration_path


def test_parse_file__directory(tmp_path: Path) -> None:
    """Test that `parse_file` rejects a directory."""

    with raises(ArgumentTypeError, match="isn't a file"):
        parse_file(str(tmp_path))


def test_parse_file__missing(configuration_path: Path) -> None:
    """Test that `parse_file` rejects a path that doesn't exist."""

    with raises(ArgumentTypeError, match="isn't a file"):
        parse_file(str(configuration_path))
