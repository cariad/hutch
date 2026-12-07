from pathlib import Path

from ansiscape import bright_green, yellow
from pytest import CaptureFixture, raises

from hutch.exceptions import ProblemFound
from hutch.immutable_checking import check_immutable
from hutch.printing import render
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def test_check_immutable(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_immutable` succeeds when Hutch would cache every file for a year."""

    (build_directory / "about").touch()
    (build_directory / "favicon.ico").touch()
    (build_directory / "index.html").touch()
    (build_directory / "robots.txt").touch()
    (build_directory / "sitemap.xml").touch()
    (build_directory / "style.css").touch()

    return_code = check_immutable(build_directory, ["txt"])
    captured = capsys.readouterr()

    expected = (
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or an ignored extension.\n"
        f"Immutable: {yellow('css')}\n"
        f"5-minute cache: {yellow('html')}, {yellow('ico')}, {yellow('txt')}, "
        f"and {yellow('xml')}\n"
    )

    assert captured.err == ""
    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_immutable__configured_immutable(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_immutable` reads immutable extensions from the configuration."""

    Path("hutch.json").write_text('{"immutable": ["png"]}')
    (build_directory / "image.png").touch()

    return_code = check_immutable(build_directory, [])
    captured = capsys.readouterr()

    expected = (
        f"Read Hutch's configuration from {bright_green('hutch.json')}.\n"
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or an ignored extension.\n"
        f"Immutable: {yellow('png')}\n"
        "5-minute cache: none\n"
    )

    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_immutable__empty(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_immutable` lists no extensions when it finds no files."""

    return_code = check_immutable(build_directory, [])
    captured = capsys.readouterr()

    expected = (
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or an ignored extension.\n"
        "Immutable: none\n"
        "5-minute cache: none\n"
    )

    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_immutable__files_not_immutable(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_immutable` lists the extensions, then raises the problem of files that Hutch wouldn't cache for a year."""

    (build_directory / "image.png").touch()
    (build_directory / "index.html").touch()
    (build_directory / "style.css").touch()

    with raises(ProblemFound) as ex:
        check_immutable(build_directory, [])

    captured = capsys.readouterr()
    explanation = render(ex.value.problem.explanation)

    expected_explanation = (
        "Hutch doesn't treat the extensions of these files in build as immutable, "
        "so bunny.net would cache them for five minutes, and browsers would ask "
        "bunny.net for a fresh copy every time:\n"
        "\n"
        "  png: image.png"
    )

    expected_out = (
        f"Immutable: {yellow('css')}\n"
        f"5-minute cache: {yellow('html')} and {yellow('png')}\n"
    )

    assert captured.out == expected_out
    assert ex.value.problem.slug is ProblemSlug.FILES_NOT_IMMUTABLE
    assert explanation == expected_explanation


def test_check_immutable__invalid_configuration(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_immutable` raises the problem of an invalid configuration, printing nothing."""

    Path("hutch.json").write_text("{")

    with raises(ProblemFound) as ex:
        check_immutable(build_directory, [])

    captured = capsys.readouterr()

    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION


def test_check_immutable__unreadable(
    capsys: CaptureFixture[str],
    unreadable_directory: Path,
) -> None:
    """Test that `check_immutable` fails, rather than pass, when it can't read a directory."""

    return_code = check_immutable(unreadable_directory, [])
    captured = capsys.readouterr()

    assert captured.err.startswith("Couldn't check every file: [Errno 13]")
    assert return_code == ReturnCode.UNHANDLED_ERROR
