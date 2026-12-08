from pathlib import Path

from hutch import Hutch
from hutch.configuration import Configuration


def test_configuration(configuration_path: Path) -> None:
    """Test that `configuration` gives the configuration that `Hutch` loaded."""

    configuration_path.write_text('{"mutable": ["txt"]}')

    hutch = Hutch(config_file=configuration_path)

    expected = Configuration(
        mutable={
            "txt",
        },
    )

    assert hutch.configuration == expected
