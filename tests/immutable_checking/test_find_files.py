from pathlib import Path

from pytest import raises

from hutch.immutable_checking import find_files


def test_find_files(tmp_path: Path) -> None:
    """Test that `find_files` finds nested files by extension, in order."""

    (tmp_path / "images" / "photos").mkdir(parents=True)
    (tmp_path / "images" / "photos" / "cat.png").touch()
    (tmp_path / "images" / "dog.png").touch()
    (tmp_path / "index.html").touch()
    (tmp_path / "logo.PNG").touch()
    (tmp_path / "style.css").touch()

    found = find_files(tmp_path)

    expected = {
        "css": (Path("style.css"),),
        "html": (Path("index.html"),),
        "png": (
            Path("images/dog.png"),
            Path("images/photos/cat.png"),
            Path("logo.PNG"),
        ),
    }

    assert found == expected


def test_find_files__broken_link(tmp_path: Path) -> None:
    """Test that `find_files` skips a link to a file that doesn't exist."""

    (tmp_path / "image.png").symlink_to(tmp_path / "missing.png")

    found = find_files(tmp_path)

    assert found == {}


def test_find_files__empty(tmp_path: Path) -> None:
    """Test that `find_files` finds nothing in an empty directory."""

    found = find_files(tmp_path)

    assert found == {}


def test_find_files__hidden(tmp_path: Path) -> None:
    """Test that `find_files` finds files in hidden directories."""

    (tmp_path / ".well-known").mkdir()
    (tmp_path / ".well-known" / "security.txt").touch()

    found = find_files(tmp_path)

    expected = {
        "txt": (Path(".well-known/security.txt"),),
    }

    assert found == expected


def test_find_files__no_extension(tmp_path: Path) -> None:
    """Test that `find_files` skips files with no extension."""

    (tmp_path / "about").mkdir()
    (tmp_path / "about" / "index").touch()
    (tmp_path / ".nojekyll").touch()

    found = find_files(tmp_path)

    assert found == {}


def test_find_files__unreadable(unreadable_directory: Path) -> None:
    """Test that `find_files` raises an error rather than skip a directory it can't read."""

    with raises(PermissionError):
        find_files(unreadable_directory)
