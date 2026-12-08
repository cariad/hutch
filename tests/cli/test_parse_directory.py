from argparse import ArgumentTypeError
from pathlib import Path

from pytest import mark, raises

from hutch.cli import parse_directory


def test_parse_directory(tmp_path: Path) -> None:
    """Test that `parse_directory` gives a directory's path."""

    parsed = parse_directory(str(tmp_path))

    assert parsed == tmp_path


@mark.parametrize(
    "value",
    [
        "",
        " ",
    ],
)
def test_parse_directory__empty(value: str) -> None:
    """Test that `parse_directory` rejects an empty path."""

    with raises(ArgumentTypeError, match="the directory can't be empty"):
        parse_directory(value)


def test_parse_directory__file(tmp_path: Path) -> None:
    """Test that `parse_directory` rejects a file."""

    path = tmp_path / "index.html"
    path.touch()

    with raises(ArgumentTypeError, match="isn't a directory"):
        parse_directory(str(path))


def test_parse_directory__missing(tmp_path: Path) -> None:
    """Test that `parse_directory` rejects a path that doesn't exist."""

    with raises(ArgumentTypeError, match="isn't a directory"):
        parse_directory(str(tmp_path / "build"))
