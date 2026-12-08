from pathlib import Path

from ansiscape import blue, bright_red, single_underline, yellow
from pytest import CaptureFixture, raises

from hutch import CachingNotAccountedFor, Hutch
from hutch.return_code import ReturnCode


def test_check_caching(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` passes silently when every file is accounted for."""

    (build_directory / "about").touch()
    (build_directory / "favicon.ico").touch()
    (build_directory / "index.html").touch()
    (build_directory / "sitemap.xml").touch()
    (build_directory / "style.css").touch()

    hutch = Hutch()

    hutch.check_caching(build_directory)
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""


def test_check_caching__configured(
    build_directory: Path,
    capsys: CaptureFixture[str],
    configuration_path: Path,
) -> None:
    """Test that `check_caching` passes configured immutable and mutable extensions."""

    configuration_path.write_text('{"immutable": ["png"], "mutable": ["txt"]}')
    (build_directory / "image.png").touch()
    (build_directory / "robots.txt").touch()

    hutch = Hutch(config_file=configuration_path)

    hutch.check_caching(build_directory)
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""


def test_check_caching__empty_mutable(
    build_directory: Path,
    configuration_path: Path,
) -> None:
    """Test that `check_caching` passes no mutable extensions for an empty list."""

    configuration_path.write_text('{"mutable": []}')
    (build_directory / "index.html").touch()

    hutch = Hutch(config_file=configuration_path)

    with raises(CachingNotAccountedFor) as ex:
        hutch.check_caching(build_directory)

    files = ex.value.problem.explanation.values[1]

    assert files == "  html: index.html"


def test_check_caching__not_accounted_for(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` prints the extensions and the problem, then raises."""

    (build_directory / "image.png").touch()
    (build_directory / "index.html").touch()
    (build_directory / "style.css").touch()

    hutch = Hutch()

    with raises(CachingNotAccountedFor) as ex:
        hutch.check_caching("build")

    captured = capsys.readouterr()

    link = "https://cariad.github.io/hutch/problems/caching-not-accounted-for/"

    expected_err = (
        f"{single_underline('PROBLEM:')}\n"
        "\n"
        "Hutch's configuration doesn't account for the extensions of these files in "
        f"{bright_red('build')}, so bunny.net would cache them for five minutes, "
        "and Hutch can't tell whether you mean that:\n"
        "\n"
        "  png: image.png\n"
        "\n"
        f"{single_underline('RESOLUTION:')}\n"
        "\n"
        f"1. If the files with the extension {yellow('png')} never change, add the "
        f"extension to immutable in {bright_red('hutch.json')}, then deploy your "
        "website. A changed immutable file needs a new filename, because browsers "
        "keep the old one, and a query string doesn't help. Each immutable "
        "extension needs two edge rules.\n"
        f"2. Otherwise, add the extension to mutable in {bright_red('hutch.json')}.\n"
        "3. Run the check again.\n"
        "\n"
        f"{single_underline('MORE DETAILS:')}\n"
        "\n"
        f"{blue(link)}\n"
        "\n"
    )

    expected_out = (
        f"Immutable: {yellow('css')}\n"
        f"5-minute cache: {yellow('html')} and {yellow('png')}\n"
    )

    assert captured.err == expected_err
    assert captured.out == expected_out
    assert ex.value.problem.exit_code == ReturnCode.CACHING_NOT_ACCOUNTED_FOR


def test_check_caching__overridden_mutable(
    build_directory: Path,
    configuration_path: Path,
) -> None:
    """Test that `check_caching` uses configured mutable extensions, not defaults."""

    configuration_path.write_text('{"mutable": ["txt"]}')
    (build_directory / "index.html").touch()

    hutch = Hutch(config_file=configuration_path)

    with raises(CachingNotAccountedFor) as ex:
        hutch.check_caching(build_directory)

    files = ex.value.problem.explanation.values[1]

    assert files == "  html: index.html"


def test_check_caching__unreadable(unreadable_directory: Path) -> None:
    """Test that `check_caching` raises rather than pass a directory it can't read."""

    hutch = Hutch()

    with raises(PermissionError):
        hutch.check_caching(unreadable_directory)
