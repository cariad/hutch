from pathlib import Path

from pytest import CaptureFixture, mark, raises

from hutch.caching import CachingSurvey, survey_caching
from hutch.configuration import Configuration


def test_survey_caching(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `survey_caching` sorts extensions by how the defaults cache them."""

    (build_directory / "about").touch()
    (build_directory / "favicon.ico").touch()
    (build_directory / "image.png").touch()
    (build_directory / "index.html").touch()
    (build_directory / "style.css").touch()

    survey = survey_caching(build_directory, Configuration())
    captured = capsys.readouterr()

    expected = CachingSurvey(
        immutable=("css",),
        mutable=("html", "ico", "png"),
        unaccounted={
            "png": (Path("image.png"),),
        },
    )

    assert captured.err == ""
    assert captured.out == ""
    assert survey == expected


def test_survey_caching__broken_link(tmp_path: Path) -> None:
    """Test that `survey_caching` skips a link to a file that doesn't exist."""

    (tmp_path / "image.png").symlink_to(tmp_path / "missing.png")

    configuration = Configuration(immutable=set(), mutable=set())

    found = survey_caching(tmp_path, configuration).unaccounted

    assert found == {}


def test_survey_caching__configured(build_directory: Path) -> None:
    """Test that `survey_caching` uses configured extensions, not Hutch's defaults."""

    (build_directory / "image.png").touch()
    (build_directory / "index.html").touch()
    (build_directory / "robots.txt").touch()
    (build_directory / "style.css").touch()

    configuration = Configuration(
        immutable={
            "png",
        },
        mutable={
            "txt",
        },
    )

    survey = survey_caching(build_directory, configuration)

    expected = CachingSurvey(
        immutable=("png",),
        mutable=("css", "html", "txt"),
        unaccounted={
            "css": (Path("style.css"),),
            "html": (Path("index.html"),),
        },
    )

    assert survey == expected


def test_survey_caching__empty(build_directory: Path) -> None:
    """Test that `survey_caching` finds nothing in an empty directory."""

    survey = survey_caching(build_directory, Configuration())

    expected = CachingSurvey(
        immutable=(),
        mutable=(),
        unaccounted={},
    )

    assert survey == expected


@mark.parametrize(
    ("path", "extension"),
    [
        ("archive.tar.gz", "gz"),
        ("fonts/font.woff2", "woff2"),
        ("my image.PNG", "png"),
        ("style.css", "css"),
        ("STYLE.CSS", "css"),
    ],
)
def test_survey_caching__extension(
    extension: str,
    path: str,
    tmp_path: Path,
) -> None:
    """Test that `survey_caching` surveys a file by its last extension, in lowercase."""

    (tmp_path / path).parent.mkdir(exist_ok=True)
    (tmp_path / path).touch()

    configuration = Configuration(immutable=set(), mutable=set())

    found = survey_caching(tmp_path, configuration).unaccounted

    expected = {
        extension: (Path(path),),
    }

    assert found == expected


def test_survey_caching__hidden(tmp_path: Path) -> None:
    """Test that `survey_caching` finds files in hidden directories."""

    (tmp_path / ".well-known").mkdir()
    (tmp_path / ".well-known" / "security.txt").touch()

    configuration = Configuration(immutable=set(), mutable=set())

    found = survey_caching(tmp_path, configuration).unaccounted

    expected = {
        "txt": (Path(".well-known/security.txt"),),
    }

    assert found == expected


def test_survey_caching__linked_directory(tmp_path: Path) -> None:
    """Test that `survey_caching` skips a link to a directory, rather than follow it."""

    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "cat.png").touch()
    (tmp_path / "pictures.png").symlink_to(tmp_path / "images")

    configuration = Configuration(immutable=set(), mutable=set())

    found = survey_caching(tmp_path, configuration).unaccounted

    expected = {
        "png": (Path("images/cat.png"),),
    }

    assert found == expected


def test_survey_caching__nested(tmp_path: Path) -> None:
    """Test that `survey_caching` finds nested files by extension, in order."""

    (tmp_path / "images" / "photos").mkdir(parents=True)
    (tmp_path / "images" / "photos" / "cat.png").touch()
    (tmp_path / "images" / "dog.png").touch()
    (tmp_path / "index.html").touch()
    (tmp_path / "logo.PNG").touch()
    (tmp_path / "style.css").touch()

    configuration = Configuration(immutable=set(), mutable=set())

    found = survey_caching(tmp_path, configuration).unaccounted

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


@mark.parametrize(
    "path",
    [
        ".nojekyll",
        "about/index",
        "page.",
        "README",
    ],
)
def test_survey_caching__no_extension(path: str, tmp_path: Path) -> None:
    """Test that `survey_caching` skips a file with no extension."""

    (tmp_path / path).parent.mkdir(exist_ok=True)
    (tmp_path / path).touch()

    configuration = Configuration(immutable=set(), mutable=set())

    found = survey_caching(tmp_path, configuration).unaccounted

    assert found == {}


def test_survey_caching__unreadable(unreadable_directory: Path) -> None:
    """Test that `survey_caching` raises rather than skip a directory it can't read."""

    with raises(PermissionError):
        survey_caching(unreadable_directory, Configuration())


def test_survey_caching__unsearchable(unsearchable_directory: Path) -> None:
    """Test that `survey_caching` raises rather than skip a file it can't check."""

    with raises(PermissionError):
        survey_caching(unsearchable_directory, Configuration())
