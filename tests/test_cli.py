from argparse import ArgumentTypeError
from importlib.metadata import version
from pathlib import Path
from unittest.mock import Mock, call

from ansiscape import blue, bright_green, bright_red, single_underline, yellow
from pytest import CaptureFixture, MonkeyPatch, mark, raises

from hutch.cli import check_caching, main, parse_directory, parse_domain, parse_file
from hutch.configuration import Configuration
from hutch.exceptions import BunnyError, ProblemFound
from hutch.problem import Problem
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


def test_main(
    mock_bunny_class: Mock,
    mock_handle: Mock,
    working_directory: Path,
) -> None:
    """Test that `main` handles the domain with the defaults and returns the code."""

    mock_handle.return_value = ReturnCode.NOT_CONFIRMED

    return_code = main(["Cariad.Engineering."])

    expected = [
        call(mock_bunny_class.return_value, "Cariad.Engineering.", Configuration()),
    ]

    assert mock_handle.call_args_list == expected
    assert return_code == ReturnCode.NOT_CONFIRMED


def test_main__bunny_error(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
    monkeypatch: MonkeyPatch,
    working_directory: Path,
) -> None:
    """Test that `main` prints a bunny.net error and returns `UNHANDLED_ERROR`."""

    monkeypatch.setenv("BUNNY_API_KEY", "test-api-key")
    mock_handle.side_effect = BunnyError(message="Pull zone not found")

    return_code = main(["cariad.engineering"])
    captured = capsys.readouterr()

    assert captured.err == "Pull zone not found\n"
    assert captured.out == ""
    assert return_code == ReturnCode.UNHANDLED_ERROR


def test_main__check_caching(
    mock_bunny_class: Mock,
    mock_check_caching: Mock,
    mock_handle: Mock,
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Test that `main` checks caching without an API key, and returns the exit code."""

    monkeypatch.delenv("BUNNY_API_KEY", raising=False)
    mock_check_caching.return_value = ReturnCode.CACHING_NOT_ACCOUNTED_FOR

    return_code = main(["--check-caching", str(tmp_path)])

    expected = [
        call(tmp_path, None),
    ]

    assert mock_bunny_class.call_count == 0
    assert mock_check_caching.call_args_list == expected
    assert mock_handle.call_count == 0
    assert return_code == ReturnCode.CACHING_NOT_ACCOUNTED_FOR


def test_main__check_caching__config(
    configuration_path: Path,
    mock_check_caching: Mock,
    tmp_path: Path,
) -> None:
    """Test that `main` checks caching with the file given by `--config`."""

    configuration_path.write_text("{}")

    main(
        [
            "--check-caching",
            str(tmp_path),
            "--config",
            str(configuration_path),
        ],
    )

    expected = [
        call(tmp_path, configuration_path),
    ]

    assert mock_check_caching.call_args_list == expected


def test_main__check_caching__domain(
    capsys: CaptureFixture[str],
    mock_check_caching: Mock,
    mock_handle: Mock,
    tmp_path: Path,
) -> None:
    """Test that `main` fails when given a domain and `--check-caching`."""

    with raises(SystemExit) as exit_info:
        main(["cariad.engineering", "--check-caching", str(tmp_path)])

    captured = capsys.readouterr()

    expected = "argument --check-caching: not allowed with argument domain"

    assert expected in captured.err
    assert exit_info.value.code == 2
    assert mock_check_caching.call_count == 0
    assert mock_handle.call_count == 0


def test_main__config(
    configuration_path: Path,
    mock_bunny_class: Mock,
    mock_handle: Mock,
) -> None:
    """Test that `main` deploys with the configuration given by `--config`."""

    configuration_path.write_text('{"maximum_edge_rules": 100}')

    main(["cariad.engineering", "--config", str(configuration_path)])

    expected = [
        call(
            mock_bunny_class.return_value,
            "cariad.engineering",
            Configuration(maximum_edge_rules=100),
        ),
    ]

    assert mock_handle.call_args_list == expected


def test_main__config__missing(
    capsys: CaptureFixture[str],
    configuration_path: Path,
    mock_handle: Mock,
) -> None:
    """Test that `main` fails with a usage error when the `--config` file is missing."""

    with raises(SystemExit) as exit_info:
        main(["cariad.engineering", "--config", str(configuration_path)])

    captured = capsys.readouterr()

    expected = f"argument --config: {str(configuration_path)!r} isn't a file"

    assert expected in captured.err
    assert exit_info.value.code == 2
    assert mock_handle.call_count == 0


def test_main__default_configuration_file(
    mock_bunny_class: Mock,
    mock_handle: Mock,
    working_directory: Path,
) -> None:
    """Test that `main` deploys with the configuration in `hutch.json` by default."""

    Path("hutch.json").write_text('{"maximum_edge_rules": 100}')

    main(["cariad.engineering"])

    expected = [
        call(
            mock_bunny_class.return_value,
            "cariad.engineering",
            Configuration(maximum_edge_rules=100),
        ),
    ]

    assert mock_handle.call_args_list == expected


def test_main__empty_label(capsys: CaptureFixture[str]) -> None:
    """Test that `main` fails with a usage error when the domain has an empty label."""

    with raises(SystemExit) as exit_info:
        main([".cariad.engineering"])

    captured = capsys.readouterr()

    expected = "argument domain: '.cariad.engineering' isn't a domain name"

    assert expected in captured.err
    assert exit_info.value.code == 2


def test_main__help(capsys: CaptureFixture[str]) -> None:
    """Test that `main` prints usage and exits successfully for `--help`."""

    with raises(SystemExit) as exit_info:
        main(["--help"])

    captured = capsys.readouterr()

    assert "usage: hutch" in captured.out
    assert exit_info.value.code == 0


def test_main__invalid_configuration(
    capsys: CaptureFixture[str],
    configuration_path: Path,
    mock_bunny_class: Mock,
    mock_handle: Mock,
) -> None:
    """Test that `main` prints an invalid configuration once, without deploying."""

    configuration_path.write_text("{")

    return_code = main(["cariad.engineering", "--config", str(configuration_path)])
    captured = capsys.readouterr()
    problems = captured.err.count("PROBLEM:")

    assert captured.out == ""
    assert mock_handle.call_count == 0
    assert problems == 1
    assert return_code == ReturnCode.INVALID_CONFIGURATION


def test_main__no_api_key(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `main` prints a message and returns `NO_API_KEY` without an API key."""

    monkeypatch.delenv("BUNNY_API_KEY", raising=False)

    return_code = main(["cariad.engineering"])
    captured = capsys.readouterr()

    expected = f"No API key at {yellow('BUNNY_API_KEY')}.\n"

    assert captured.err == expected
    assert mock_handle.call_count == 0
    assert return_code == ReturnCode.NO_API_KEY


def test_main__no_arguments(capsys: CaptureFixture[str]) -> None:
    """Test that `main` fails with a usage error when there are no arguments."""

    with raises(SystemExit) as exit_info:
        main([])

    captured = capsys.readouterr()

    assert "one of the arguments domain --check-caching is required" in captured.err
    assert "usage: hutch" in captured.err
    assert exit_info.value.code == 2


def test_main__problem_found(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
    monkeypatch: MonkeyPatch,
    problem: Problem,
    working_directory: Path,
) -> None:
    """Test that `main` prints a deployment's problem and returns its exit code."""

    monkeypatch.setenv("BUNNY_API_KEY", "test-api-key")
    mock_handle.side_effect = ProblemFound(problem)

    return_code = main(["cariad.engineering"])
    captured = capsys.readouterr()

    expected = (
        f"{single_underline('PROBLEM:')}\n"
        "\n"
        f"{yellow('cariad.engineering')} has a problem.\n"
        "\n"
        f"{single_underline('RESOLUTION:')}\n"
        "\n"
        f"Fix {yellow('cariad.engineering')}.\n"
        "\n"
        f"{single_underline('MORE DETAILS:')}\n"
        "\n"
        f"{blue('https://cariad.github.io/hutch/problems/no-dns-zone/')}\n"
        "\n"
    )

    assert captured.err == expected
    assert captured.out == ""
    assert return_code == ReturnCode.NO_DNS_ZONE


def test_main__verb(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
) -> None:
    """Test that `main` fails with a usage error when a verb comes before the domain."""

    with raises(SystemExit) as exit_info:
        main(["deploy", "cariad.engineering"])

    captured = capsys.readouterr()

    assert "unrecognized arguments: cariad.engineering" in captured.err
    assert exit_info.value.code == 2
    assert mock_handle.call_count == 0


def test_main__version(capsys: CaptureFixture[str]) -> None:
    """Test that `main` prints the version and exits successfully for `--version`."""

    with raises(SystemExit) as exit_info:
        main(["--version"])

    captured = capsys.readouterr()

    assert captured.out.strip() == version("hutch")
    assert exit_info.value.code == 0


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


@mark.parametrize(
    "domain",
    [
        "",
        ".",
        ".cariad.engineering",
        "blog..cariad.engineering",
    ],
)
def test_parse_domain__empty_label(domain: str) -> None:
    """Test that `parse_domain` rejects a domain name with an empty label."""

    with raises(ArgumentTypeError, match="isn't a domain name"):
        parse_domain(domain)


@mark.parametrize(
    "domain",
    [
        "blog.cariad.engineering",
        "cariad.engineering",
        "Cariad.Engineering.",
    ],
)
def test_parse_domain__valid(domain: str) -> None:
    """Test that `parse_domain` gives a valid domain name back as given."""

    parsed = parse_domain(domain)

    assert parsed == domain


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
