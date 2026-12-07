from argparse import ArgumentTypeError
from importlib.metadata import version
from pathlib import Path
from unittest.mock import Mock, call

from ansiscape import blue, single_underline, yellow
from pytest import CaptureFixture, MonkeyPatch, mark, raises

from hutch.cli import main, parse_directory, parse_domain, parse_extension
from hutch.exceptions import BunnyError, ProblemFound
from hutch.problem import Problem
from hutch.return_code import ReturnCode


def test_main(
    mock_bunny_class: Mock,
    mock_handle: Mock,
) -> None:
    """Test that `main` handles the domain as given and returns the exit code."""

    mock_handle.return_value = ReturnCode.NOT_CONFIRMED

    return_code = main(["Cariad.Engineering."])

    expected = [
        call(mock_bunny_class.return_value, "Cariad.Engineering."),
    ]

    assert mock_handle.call_args_list == expected
    assert return_code == ReturnCode.NOT_CONFIRMED


def test_main__bunny_error(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `main` prints a bunny.net error and returns `UNHANDLED_ERROR`."""

    monkeypatch.setenv("BUNNY_API_KEY", "test-api-key")
    mock_handle.side_effect = BunnyError(message="Pull zone not found")

    return_code = main(["cariad.engineering"])
    captured = capsys.readouterr()

    assert captured.err == "Pull zone not found\n"
    assert captured.out == ""
    assert return_code == ReturnCode.UNHANDLED_ERROR


def test_main__check_immutable(
    mock_bunny_class: Mock,
    mock_check_immutable: Mock,
    monkeypatch: MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Test that `main` checks immutability."""

    monkeypatch.delenv("BUNNY_API_KEY", raising=False)

    return_code = main(
        [
            "--check-immutable",
            str(tmp_path),
            "--ignore",
            "html",
            "txt",
            "--ignore",
            "xml",
        ],
    )

    expected = [
        call(tmp_path, ["html", "txt", "xml"]),
    ]

    assert mock_bunny_class.call_count == 0
    assert mock_check_immutable.call_args_list == expected
    assert return_code == ReturnCode.SUCCESS


def test_main__check_immutable__domain(
    capsys: CaptureFixture[str],
    mock_check_immutable: Mock,
    mock_handle: Mock,
    tmp_path: Path,
) -> None:
    """Test that `main` fails when given a domain and `--check-immutable`."""

    with raises(SystemExit) as exit_info:
        main(["cariad.engineering", "--check-immutable", str(tmp_path)])

    captured = capsys.readouterr()

    assert (
        "argument --check-immutable: not allowed with argument domain" in captured.err
    )
    assert exit_info.value.code == 2
    assert mock_check_immutable.call_count == 0
    assert mock_handle.call_count == 0


def test_main__check_immutable__invalid_ignore(
    capsys: CaptureFixture[str],
    mock_check_immutable: Mock,
    tmp_path: Path,
) -> None:
    """Test that `main` fails when an ignored extension is invalid."""

    with raises(SystemExit) as exit_info:
        main(["--check-immutable", str(tmp_path), "--ignore", ".html"])

    captured = capsys.readouterr()

    assert "argument --ignore: '.html' isn't an extension." in captured.err
    assert exit_info.value.code == 2
    assert mock_check_immutable.call_count == 0


def test_main__check_immutable__no_ignore(
    mock_check_immutable: Mock,
    tmp_path: Path,
) -> None:
    """Test that `main` passes no extra extensions to ignore by default."""

    main(["--check-immutable", str(tmp_path)])

    expected = [
        call(tmp_path, []),
    ]

    assert mock_check_immutable.call_args_list == expected


def test_main__check_immutable__problem_found(
    capsys: CaptureFixture[str],
    mock_check_immutable: Mock,
    problem: Problem,
    tmp_path: Path,
) -> None:
    """Test that `main` prints a problem and returns its exit code."""

    mock_check_immutable.side_effect = ProblemFound(problem)

    return_code = main(["--check-immutable", str(tmp_path)])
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


def test_main__empty_label(capsys: CaptureFixture[str]) -> None:
    """Test that `main` fails with a usage error when the domain name has an empty label."""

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


def test_main__ignore_without_check_immutable(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
) -> None:
    """Test that `main` fails with a usage error when `--ignore` is given without `--check-immutable`."""

    with raises(SystemExit) as exit_info:
        main(["cariad.engineering", "--ignore", "html"])

    captured = capsys.readouterr()

    expected = "argument --ignore: not allowed without argument --check-immutable"

    assert expected in captured.err
    assert exit_info.value.code == 2
    assert mock_handle.call_count == 0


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

    assert "one of the arguments domain --check-immutable is required" in captured.err
    assert "usage: hutch" in captured.err
    assert exit_info.value.code == 2


def test_main__problem_found(
    capsys: CaptureFixture[str],
    mock_handle: Mock,
    monkeypatch: MonkeyPatch,
    problem: Problem,
) -> None:
    """Test that `main` prints the problem that prevented a deployment and returns its exit code."""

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
    """Test that `parse_directory` rejects an empty path, rather than use the working directory."""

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


@mark.parametrize(
    "extension",
    [
        "",
        ".html",
        "HTML",
        "tar.gz",
    ],
)
def test_parse_extension__invalid(extension: str) -> None:
    """Test that `parse_extension` rejects anything but lowercase letters and digits."""

    with raises(
        ArgumentTypeError, match="Extensions must be lowercase letters and digits"
    ):
        parse_extension(extension)


@mark.parametrize(
    "extension",
    [
        "html",
        "mp4",
    ],
)
def test_parse_extension__valid(extension: str) -> None:
    """Test that `parse_extension` gives a valid extension back as given."""

    parsed = parse_extension(extension)

    assert parsed == extension
