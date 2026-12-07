from pathlib import Path

from pytest import mark

from hutch.immutable_checking import get_extension


@mark.parametrize(
    ("path", "expected"),
    [
        ("archive.tar.gz", "gz"),
        ("fonts/font.woff2", "woff2"),
        ("my image.PNG", "png"),
        ("style.css", "css"),
        ("STYLE.CSS", "css"),
    ],
)
def test_get_extension(path: str, expected: str) -> None:
    """Test that `get_extension` gives a file's last extension, in lowercase."""

    extension = get_extension(Path(path))

    assert extension == expected


@mark.parametrize(
    "path",
    [
        ".nojekyll",
        "about/index",
        "page.",
        "README",
    ],
)
def test_get_extension__none(path: str) -> None:
    """Test that `get_extension` gives `None` for a file with no extension."""

    extension = get_extension(Path(path))

    assert extension is None
