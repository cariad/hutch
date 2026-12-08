from pathlib import Path

from ansiscape import bright_green, bright_red
from pytest import CaptureFixture

from hutch.cli import init
from hutch.return_code import ReturnCode


def test_init(
    capsys: CaptureFixture[str],
    configuration_path: Path,
) -> None:
    """Test that `init` writes the configuration file and says so."""

    return_code = init(configuration_path)
    captured = capsys.readouterr()

    path = bright_green(str(configuration_path))
    expected = f"Wrote Hutch's default configuration to {path}.\n"

    assert captured.err == ""
    assert captured.out == expected
    assert configuration_path.is_file()
    assert return_code == ReturnCode.SUCCESS


def test_init__exists(
    capsys: CaptureFixture[str],
    configuration_path: Path,
) -> None:
    """Test that `init` stops without overwriting a file that already exists."""

    configuration_path.write_text("{}")

    return_code = init(configuration_path)
    captured = capsys.readouterr()

    expected = f"{bright_red(str(configuration_path))} already exists.\n"

    assert captured.err == expected
    assert captured.out == ""
    assert configuration_path.read_text() == "{}"
    assert return_code == ReturnCode.CONFIGURATION_FILE_EXISTS
