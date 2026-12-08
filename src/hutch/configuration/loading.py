from pathlib import Path

from pydantic import ValidationError

from hutch.exceptions import ProblemFound
from hutch.problems import invalid_configuration, too_many_edge_rules

from .configuration import Configuration
from .defaults import CONFIGURATION_PATH


def load_configuration(path: Path | None = None) -> Configuration:
    """
    Load Hutch's configuration from a JSON file, and check that a deployment can use it.

    Args:
        path: Path to the configuration file. `CONFIGURATION_PATH` is loaded if omitted.

    Returns:
        Configuration, or the default configuration if the path is omitted and
        `CONFIGURATION_PATH` doesn't exist.

    Raises:
        FileNotFoundError: The path was given, and the file doesn't exist.
        ProblemFound: The configuration file can't be used, or the configuration needs
            more edge rules than a pull zone is allowed.
    """

    used_path = path or CONFIGURATION_PATH

    try:
        # Pydantic decodes the bytes itself, so a file that isn't UTF-8 fails validation
        # instead of raising a decoding error.
        configuration = Configuration.model_validate_json(used_path.read_bytes())

    except FileNotFoundError:
        if path is not None:
            raise

        configuration = Configuration()

    except (OSError, ValidationError) as ex:
        raise ProblemFound(invalid_configuration(ex, used_path)) from ex

    edge_rules = configuration.count_edge_rules()
    maximum_edge_rules = configuration.maximum_edge_rules

    if edge_rules > maximum_edge_rules:
        problem = too_many_edge_rules(edge_rules, maximum_edge_rules, used_path)
        raise ProblemFound(problem)

    return configuration
