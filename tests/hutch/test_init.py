from pathlib import Path

from ansiscape import bright_red, single_underline
from pytest import CaptureFixture, raises

from hutch import Hutch
from hutch.configuration import Configuration
from hutch.exceptions import ProblemFound
from hutch.problem_slug import ProblemSlug


def test_init(build_directory: Path, capsys: CaptureFixture[str]) -> None:
    """Test that `Hutch` silently uses defaults without a path or `hutch.json`."""

    hutch = Hutch()
    captured = capsys.readouterr()

    expected = Configuration()

    assert captured.err == ""
    assert captured.out == ""
    assert hutch.config_file == Path("hutch.json")
    assert hutch.configuration == expected


def test_init__config_file(configuration_path: Path) -> None:
    """Test that `Hutch` loads the configuration file it's given."""

    configuration_path.write_text('{"mutable": ["txt"]}')

    hutch = Hutch(config_file=configuration_path)

    expected = Configuration(
        mutable={
            "txt",
        },
    )

    assert hutch.config_file == configuration_path
    assert hutch.configuration == expected


def test_init__config_file__string(configuration_path: Path) -> None:
    """Test that `Hutch` takes the path to its configuration file as a string."""

    configuration_path.write_text('{"maximum_edge_rules": 100}')

    hutch = Hutch(config_file=str(configuration_path))

    expected = Configuration(maximum_edge_rules=100)

    assert hutch.config_file == configuration_path
    assert hutch.configuration == expected


def test_init__default_config_file(build_directory: Path) -> None:
    """Test that `Hutch` loads `hutch.json` without a path."""

    Path("hutch.json").write_text('{"immutable": ["png"]}')

    hutch = Hutch()

    expected = Configuration(
        immutable={
            "png",
        },
    )

    assert hutch.configuration == expected


def test_init__invalid_configuration(
    capsys: CaptureFixture[str],
    configuration_path: Path,
) -> None:
    """Test that `Hutch` prints the problem of an invalid configuration, then raises."""

    configuration_path.write_text("{")

    with raises(ProblemFound) as ex:
        Hutch(config_file=configuration_path)

    captured = capsys.readouterr()
    path = str(configuration_path)

    expected = (
        f"{single_underline('PROBLEM:')}\n"
        "\n"
        f"Hutch needs to read its configuration from {bright_red(path)}, but "
        "couldn't.\n"
    )

    assert captured.err.startswith(expected)
    assert captured.out == ""
    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION


def test_init__missing_config_file(
    capsys: CaptureFixture[str],
    configuration_path: Path,
) -> None:
    """Test that `Hutch` fails when the configuration file it's given doesn't exist."""

    with raises(FileNotFoundError):
        Hutch(config_file=configuration_path)

    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""


def test_init__too_many_edge_rules(
    capsys: CaptureFixture[str],
    configuration_path: Path,
) -> None:
    """Test that `Hutch` prints the problem of too many edge rules, then raises."""

    configuration_path.write_text('{"maximum_edge_rules": 8}')

    with raises(ProblemFound) as ex:
        Hutch(config_file=configuration_path)

    captured = capsys.readouterr()

    assert captured.err.count("PROBLEM:") == 1
    assert ex.value.problem.slug is ProblemSlug.TOO_MANY_EDGE_RULES
