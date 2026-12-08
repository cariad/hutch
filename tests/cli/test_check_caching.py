from pathlib import Path

from ansiscape import bright_green, bright_red, yellow
from pytest import CaptureFixture

from hutch.cli import check_caching
from hutch.return_code import ReturnCode


def test_check_caching(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` succeeds and lists the extensions."""

    (build_directory / "about").touch()
    (build_directory / "favicon.ico").touch()
    (build_directory / "index.html").touch()
    (build_directory / "sitemap.xml").touch()
    (build_directory / "style.css").touch()

    return_code = check_caching(build_directory, None)
    captured = capsys.readouterr()

    expected = (
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or a mutable extension.\n"
        f"Immutable: {yellow('css')}\n"
        f"5-minute cache: {yellow('html')}, {yellow('ico')}, and {yellow('xml')}\n"
    )

    assert captured.err == ""
    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_caching__configuration_path(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` reads the given configuration file, and says so."""

    Path("site.hutch.json").write_text('{"immutable": ["png"], "mutable": ["txt"]}')
    (build_directory / "image.png").touch()
    (build_directory / "robots.txt").touch()

    return_code = check_caching(build_directory, Path("site.hutch.json"))
    captured = capsys.readouterr()

    expected = (
        f"Read Hutch's configuration from {bright_green('site.hutch.json')}.\n"
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or a mutable extension.\n"
        f"Immutable: {yellow('png')}\n"
        f"5-minute cache: {yellow('txt')}\n"
    )

    assert captured.err == ""
    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_caching__default_configuration_path(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` reads `hutch.json` without a configuration file."""

    Path("hutch.json").write_text('{"immutable": ["png"]}')
    (build_directory / "image.png").touch()

    return_code = check_caching(build_directory, None)
    captured = capsys.readouterr()

    expected = (
        f"Read Hutch's configuration from {bright_green('hutch.json')}.\n"
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or a mutable extension.\n"
        f"Immutable: {yellow('png')}\n"
        "5-minute cache: none\n"
    )

    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_caching__found_configuration_path(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` names the configuration file it found."""

    Path(".config").mkdir()
    Path(".config/.hutch.json").write_text('{"immutable": ["png"]}')
    (build_directory / "image.png").touch()

    return_code = check_caching(build_directory, None)
    captured = capsys.readouterr()

    expected = (
        f"Read Hutch's configuration from {bright_green('.config/.hutch.json')}.\n"
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or a mutable extension.\n"
        f"Immutable: {yellow('png')}\n"
        "5-minute cache: none\n"
    )

    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_caching__empty(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` lists no extensions when it finds no files."""

    return_code = check_caching(build_directory, None)
    captured = capsys.readouterr()

    expected = (
        f"Hutch would cache every file in {bright_green('build')} for a year, "
        "except files with no extension or a mutable extension.\n"
        "Immutable: none\n"
        "5-minute cache: none\n"
    )

    assert captured.out == expected
    assert return_code == ReturnCode.SUCCESS


def test_check_caching__not_accounted_for(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` prints a caching problem once and returns its code."""

    (build_directory / "image.png").touch()
    (build_directory / "index.html").touch()
    (build_directory / "style.css").touch()

    return_code = check_caching(build_directory, None)
    captured = capsys.readouterr()

    problems = captured.err.count("PROBLEM:")

    expected = (
        f"Immutable: {yellow('css')}\n"
        f"5-minute cache: {yellow('html')} and {yellow('png')}\n"
    )

    expected_problem = f"the extensions of these files in {bright_red('build')}"

    assert captured.out == expected
    assert expected_problem in captured.err
    assert problems == 1
    assert return_code == ReturnCode.CACHING_NOT_ACCOUNTED_FOR


def test_check_caching__invalid_configuration(
    build_directory: Path,
    capsys: CaptureFixture[str],
) -> None:
    """Test that `check_caching` prints an invalid configuration once, with its code."""

    Path("hutch.json").write_text("{")

    return_code = check_caching(build_directory, None)
    captured = capsys.readouterr()

    assert captured.err.count("PROBLEM:") == 1
    assert captured.out == ""
    assert return_code == ReturnCode.INVALID_CONFIGURATION


def test_check_caching__unreadable(
    capsys: CaptureFixture[str],
    unreadable_directory: Path,
) -> None:
    """Test that `check_caching` fails rather than pass a directory it can't read."""

    return_code = check_caching(unreadable_directory, None)
    captured = capsys.readouterr()

    assert captured.err.startswith("Couldn't check every file: [Errno 13]")
    assert return_code == ReturnCode.UNHANDLED_ERROR


def test_check_caching__unsearchable(
    capsys: CaptureFixture[str],
    unsearchable_directory: Path,
) -> None:
    """Test that `check_caching` fails when it can't check a file."""

    return_code = check_caching(unsearchable_directory, None)
    captured = capsys.readouterr()

    assert captured.err.startswith("Couldn't check every file: [Errno 13]")
    assert return_code == ReturnCode.UNHANDLED_ERROR
