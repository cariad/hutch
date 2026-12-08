from importlib.metadata import version
from pathlib import Path
from unittest.mock import Mock, call

from ansiscape import blue, single_underline, yellow
from pytest import CaptureFixture, MonkeyPatch, raises

from hutch.cli import main
from hutch.configuration import Configuration
from hutch.exceptions import BunnyError, ProblemFound
from hutch.problem import Problem
from hutch.return_code import ReturnCode


def test_main(
    mock_bunny_class: Mock,
    mock_handle: Mock,
    working_directory: Path,
) -> None:
    """Test that `main` deploys the domain with the defaults and returns the code."""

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


def test_main__init(
    mock_bunny_class: Mock,
    mock_handle: Mock,
    mock_init: Mock,
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `main` initializes `hutch.json` without an API key, and returns."""

    monkeypatch.delenv("BUNNY_API_KEY", raising=False)
    mock_init.return_value = ReturnCode.CONFIGURATION_FILE_EXISTS

    return_code = main(["--init"])

    expected = [
        call(Path("hutch.json")),
    ]

    assert mock_bunny_class.call_count == 0
    assert mock_handle.call_count == 0
    assert mock_init.call_args_list == expected
    assert return_code == ReturnCode.CONFIGURATION_FILE_EXISTS


def test_main__init__domain(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
    mock_init: Mock,
) -> None:
    """Test that `main` fails when given a domain and `--init`."""

    with raises(SystemExit) as exit_info:
        main(["cariad.engineering", "--init"])

    captured = capsys.readouterr()

    expected = "argument --init: not allowed with argument domain"

    assert expected in captured.err
    assert exit_info.value.code == 2
    assert mock_handle.call_count == 0
    assert mock_init.call_count == 0


def test_main__init__path(mock_init: Mock) -> None:
    """Test that `main` initializes the configuration file at the given path."""

    main(["--init", "site.hutch.json"])

    expected = [
        call(Path("site.hutch.json")),
    ]

    assert mock_init.call_args_list == expected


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

    expected = "one of the arguments domain --check-caching --init is required"

    assert expected in captured.err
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
