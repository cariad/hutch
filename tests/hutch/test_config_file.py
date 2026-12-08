from pathlib import Path

from hutch import Hutch


def test_config_file(configuration_path: Path) -> None:
    """Test that `config_file` gives the path that `Hutch` was given."""

    configuration_path.write_text("{}")

    hutch = Hutch(config_file=configuration_path)

    assert hutch.config_file == configuration_path


def test_config_file__default(build_directory: Path) -> None:
    """Test that `config_file` gives `hutch.json` when `Hutch` wasn't given a path."""

    hutch = Hutch()

    expected = Path("hutch.json")

    assert hutch.config_file == expected


def test_config_file__found(build_directory: Path) -> None:
    """Test that `config_file` gives the file found when `Hutch` wasn't given a path."""

    Path(".config").mkdir()
    Path(".config/hutch.json").write_text("{}")

    hutch = Hutch()

    expected = Path(".config/hutch.json")

    assert hutch.config_file == expected
