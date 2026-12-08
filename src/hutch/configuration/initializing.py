from json import dumps
from pathlib import Path

from .defaults import DEFAULT_CONTENT_TYPES, DEFAULT_IMMUTABLE, DEFAULT_MUTABLE


def initialize_configuration(path: Path) -> None:
    """
    Write a configuration file that lists Hutch's default content types and extensions.

    The file lists the default content types, and the default extensions of immutable
    and mutable files, so they can be edited instead of replaced. It's JSON, indented by
    two spaces.

    Args:
        path: Path to write the configuration file to.

    Raises:
        FileExistsError: A file already exists at the path.
    """

    configuration = {
        "content_types": dict(sorted(DEFAULT_CONTENT_TYPES.items())),
        "immutable": sorted(DEFAULT_IMMUTABLE),
        "mutable": sorted(DEFAULT_MUTABLE),
    }

    # Exclusive creation fails, rather than overwrite a file that already exists.
    with path.open("x", encoding="utf-8") as file:
        file.write(dumps(configuration, indent=2) + "\n")
