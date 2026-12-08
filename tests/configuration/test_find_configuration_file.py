from pathlib import Path

from hutch.configuration import find_configuration_file


def test_find_configuration_file__config_directory(working_directory: Path) -> None:
    """Test that `find_configuration_file` finds `hutch.json` in `.config`."""

    Path(".config").mkdir()
    Path(".config/hutch.json").touch()

    path = find_configuration_file()
    expected = Path(".config/hutch.json")

    assert path == expected


def test_find_configuration_file__config_directory_hidden(
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` finds `.hutch.json` in `.config`."""

    Path(".config").mkdir()
    Path(".config/.hutch.json").touch()

    path = find_configuration_file()
    expected = Path(".config/.hutch.json")

    assert path == expected


def test_find_configuration_file__config_directory_over_home(
    home_directory: Path,
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` prefers `.config` to the home directory."""

    Path(".config").mkdir()
    Path(".config/.hutch.json").touch()
    (home_directory / "hutch.json").touch()

    path = find_configuration_file()
    expected = Path(".config/.hutch.json")

    assert path == expected


def test_find_configuration_file__directory_skipped(working_directory: Path) -> None:
    """Test that `find_configuration_file` skips a directory named like a file."""

    Path(".config").mkdir()
    Path(".config/hutch.json").touch()
    Path(".hutch.json").mkdir()

    path = find_configuration_file()
    expected = Path(".config/hutch.json")

    assert path == expected


def test_find_configuration_file__home(
    home_directory: Path,
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` finds `hutch.json` in the home directory."""

    (home_directory / "hutch.json").touch()

    path = find_configuration_file()
    expected = home_directory / "hutch.json"

    assert path == expected


def test_find_configuration_file__home_hidden(
    home_directory: Path,
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` finds `.hutch.json` in the home directory."""

    (home_directory / ".hutch.json").touch()

    path = find_configuration_file()
    expected = home_directory / ".hutch.json"

    assert path == expected


def test_find_configuration_file__home_over_home_hidden(
    home_directory: Path,
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` prefers `~/hutch.json` to `~/.hutch.json`."""

    (home_directory / ".hutch.json").touch()
    (home_directory / "hutch.json").touch()

    path = find_configuration_file()
    expected = home_directory / "hutch.json"

    assert path == expected


def test_find_configuration_file__missing(working_directory: Path) -> None:
    """Test that `find_configuration_file` gives `None` without a configuration file."""

    path = find_configuration_file()

    assert path is None


def test_find_configuration_file__working_directory(working_directory: Path) -> None:
    """Test that `find_configuration_file` finds `./hutch.json`."""

    Path("hutch.json").touch()

    path = find_configuration_file()
    expected = Path("hutch.json")

    assert path == expected


def test_find_configuration_file__working_directory_hidden(
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` finds `./.hutch.json`."""

    Path(".hutch.json").touch()

    path = find_configuration_file()
    expected = Path(".hutch.json")

    assert path == expected


def test_find_configuration_file__working_directory_hidden_over_config_directory(
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` prefers `.hutch.json` to `.config`."""

    Path(".config").mkdir()
    Path(".config/hutch.json").touch()
    Path(".hutch.json").touch()

    path = find_configuration_file()
    expected = Path(".hutch.json")

    assert path == expected


def test_find_configuration_file__working_directory_over_hidden(
    working_directory: Path,
) -> None:
    """Test that `find_configuration_file` prefers `hutch.json` to `.hutch.json`."""

    Path(".hutch.json").touch()
    Path("hutch.json").touch()

    path = find_configuration_file()
    expected = Path("hutch.json")

    assert path == expected
