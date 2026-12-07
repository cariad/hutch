from pydantic import ValidationError

from hutch.configuration import Configuration, load_config
from hutch.edge_rules import count_edge_rules
from hutch.exceptions import ProblemFound
from hutch.problems import invalid_configuration, too_many_edge_rules


def load_configuration() -> Configuration:
    """
    Load Hutch's configuration, and check that a deployment can use it.

    Returns:
        Configuration, or the default configuration if the file doesn't exist.

    Raises:
        ProblemFound: The configuration file can't be used, or the configuration
            needs more edge rules than a pull zone is allowed.
    """

    try:
        configuration = load_config()

    except (OSError, ValidationError) as ex:
        raise ProblemFound(invalid_configuration(ex)) from ex

    edge_rules = count_edge_rules(configuration)
    maximum_edge_rules = configuration.maximum_edge_rules

    if edge_rules > maximum_edge_rules:
        raise ProblemFound(too_many_edge_rules(edge_rules, maximum_edge_rules))

    return configuration
