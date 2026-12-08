from pathlib import Path

from pydantic import ValidationError

from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


def _describe(error: OSError | ValidationError) -> str:
    """
    Describe why a configuration file couldn't be used.

    Args:
        error: Error raised while loading the configuration file.

    Returns:
        Description, with one line per validation error.
    """

    if isinstance(error, OSError):
        return str(error)

    lines: list[str] = []

    for detail in error.errors(include_url=False):
        # Pydantic marks a dictionary key's own error with a "[key]" location.
        location = " > ".join(str(p) for p in detail["loc"] if p != "[key]")
        message = detail["msg"]
        lines.append(f"{location}: {message}" if location else message)

    return "\n".join(lines)


def invalid_configuration(
    error: OSError | ValidationError,
    configuration_path: Path,
) -> Problem:
    """
    Make the problem of the configuration file not being usable.

    Args:
        error: Error raised while loading the configuration file.
        configuration_path: Path to the configuration file.

    Returns:
        Problem.
    """

    path = str(configuration_path)
    reason = _describe(error)

    return Problem(
        exit_code=ReturnCode.INVALID_CONFIGURATION,
        explanation=t"""
            Hutch needs to read its configuration from {path:bad}, but couldn't.

            {reason}
        """,
        resolution=t"""
            1. Fix {path:bad}. See https://cariad.github.io/hutch/configuration/ for help.
            2. Run Hutch again.
        """,
        slug=ProblemSlug.INVALID_CONFIGURATION,
    )
