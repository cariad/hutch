from pathlib import Path

from pydantic import ValidationError

from hutch.exceptions import ProblemFound
from hutch.problems import invalid_configuration, too_many_edge_rules

from .configuration import Configuration
from .defaults import CONFIGURATION_DIRECTORIES, CONFIGURATION_FILENAMES


def find_configuration_file() -> Path | None:
    """
    Find the nearest configuration file.

    Returns:
        Path to the configuration file, or `None` if none was found.
    """

    for directory in CONFIGURATION_DIRECTORIES:
        for filename in CONFIGURATION_FILENAMES:
            path = directory.expanduser() / filename

            if path.is_file():
                return path

    return None


def load_configuration(path: Path | None = None) -> Configuration:
    """
    Load Hutch's configuration from a JSON file, and check that a deployment can use it.

    Args:
        path: Path to the configuration file, or leave empty to discover the nearest
            configuration.

    Returns:
        Configuration, or the default configuration if the path is omitted and no
        configuration file was found.

    Raises:
        FileNotFoundError: The path was given, and the file doesn't exist.
        ProblemFound: The configuration file can't be used, or the configuration needs
            more edge rules than a pull zone is allowed.
    """

    used_path = path or find_configuration_file()

    if used_path is None:
        return Configuration()

    try:
        # Pydantic decodes the bytes itself, so a file that isn't UTF-8 fails validation
        # instead of raising a decoding error.
        configuration = Configuration.model_validate_json(used_path.read_bytes())

    # A missing file is the caller's mistake, not a problem with the configuration, so
    # it's raised before the catch-all for other errors that the file can't be read by.
    except FileNotFoundError:
        raise

    except (OSError, ValidationError) as ex:
        raise ProblemFound(invalid_configuration(ex, used_path)) from ex

    edge_rules = configuration.count_edge_rules()
    maximum_edge_rules = configuration.maximum_edge_rules

    if edge_rules > maximum_edge_rules:
        problem = too_many_edge_rules(edge_rules, maximum_edge_rules, used_path)
        raise ProblemFound(problem)

    return configuration
