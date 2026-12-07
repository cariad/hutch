from unittest.mock import Mock

from pydantic import ValidationError
from pytest import raises

from hutch.configuration import Configuration
from hutch.exceptions import ProblemFound
from hutch.loading import load_configuration
from hutch.problem_slug import ProblemSlug


def test_load_configuration(mock_load_config: Mock) -> None:
    """Test that `load_configuration` gives the loaded configuration."""

    mock_load_config.return_value = Configuration(immutable={"svg"})

    configuration = load_configuration()

    expected = Configuration(immutable={"svg"})

    assert configuration == expected


def test_load_configuration__invalid(
    configuration_validation_error: ValidationError,
    mock_load_config: Mock,
) -> None:
    """Test that `load_configuration` raises the problem of an invalid configuration."""

    mock_load_config.side_effect = configuration_validation_error

    with raises(ProblemFound) as ex:
        load_configuration()

    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION


def test_load_configuration__maximum_edge_rules(mock_load_config: Mock) -> None:
    """Test that `load_configuration` allows a configuration that needs exactly the most edge rules."""

    mock_load_config.return_value = Configuration(maximum_edge_rules=9)

    configuration = load_configuration()

    expected = Configuration(maximum_edge_rules=9)

    assert configuration == expected


def test_load_configuration__too_many_edge_rules(mock_load_config: Mock) -> None:
    """Test that `load_configuration` raises the problem of needing too many edge rules."""

    mock_load_config.return_value = Configuration(maximum_edge_rules=8)

    with raises(ProblemFound) as ex:
        load_configuration()

    assert ex.value.problem.slug is ProblemSlug.TOO_MANY_EDGE_RULES


def test_load_configuration__unreadable(mock_load_config: Mock) -> None:
    """Test that `load_configuration` raises the problem of an unreadable configuration file."""

    mock_load_config.side_effect = PermissionError(
        13,
        "Permission denied",
        "hutch.json",
    )

    with raises(ProblemFound) as ex:
        load_configuration()

    assert ex.value.problem.slug is ProblemSlug.INVALID_CONFIGURATION
