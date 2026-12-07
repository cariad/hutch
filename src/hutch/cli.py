import sys
from argparse import ArgumentParser, ArgumentTypeError
from collections.abc import Sequence
from importlib.metadata import version
from logging import DEBUG, basicConfig
from pathlib import Path

from ansiscape import yellow
from pydantic import TypeAdapter, ValidationError

from hutch.bunny import Bunny
from hutch.configuration import Extension
from hutch.domains import normalize_domain
from hutch.exceptions import BunnyError, NoApiKey, ProblemFound
from hutch.handle import handle
from hutch.immutable_checking import DEFAULT_IGNORE, check_immutable
from hutch.printing import to_list
from hutch.reporting import print_problem
from hutch.return_code import ReturnCode

_EXTENSION: TypeAdapter[str] = TypeAdapter(Extension)
"""Validates a filename extension as Hutch's configuration does."""


def main(args: Sequence[str] | None = None) -> ReturnCode:
    """
    Run the `hutch` command and return its exit code.

    Args:
        args: Command line arguments.

    Returns:
        Exit code.
    """

    parser = make_parser()
    parsed = parser.parse_args(args)

    if parsed.ignore and parsed.check_immutable is None:
        parser.error(
            "argument --ignore: not allowed without argument --check-immutable"
        )

    if parsed.debug:
        basicConfig(level=DEBUG)

    try:
        if parsed.check_immutable is not None:
            return check_immutable(
                parsed.check_immutable,
                parsed.ignore,
            )

        return handle(Bunny(), parsed.domain)

    except BunnyError as ex:
        print(str(ex), file=sys.stderr)
        return ReturnCode.UNHANDLED_ERROR

    except NoApiKey:
        print(
            f"No API key at {yellow('BUNNY_API_KEY')}.",
            file=sys.stderr,
        )

        return ReturnCode.NO_API_KEY

    except ProblemFound as ex:
        print_problem(ex.problem)
        return ex.problem.exit_code


def make_parser() -> ArgumentParser:
    """
    Make the argument parser for the `hutch` command.

    Returns:
        Argument parser.
    """

    parser = ArgumentParser(
        prog="hutch",
        description="Website hosting in bunny.net.",
    )

    command = parser.add_mutually_exclusive_group(required=True)

    command.add_argument(
        "domain",
        help="domain of the website to deploy",
        nargs="?",
        type=parse_domain,
    )

    command.add_argument(
        "--check-immutable",
        help="check that Hutch would cache every file in a directory for a year",
        metavar="DIRECTORY",
        type=parse_directory,
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="log debug messages",
    )

    parser.add_argument(
        "--ignore",
        action="extend",
        default=[],
        help=(
            "filename extensions for --check-immutable to ignore, as well as "
            f"{to_list(sorted(DEFAULT_IGNORE))}"
        ),
        metavar="EXTENSION",
        nargs="+",
        type=parse_extension,
    )

    parser.add_argument(
        "--version",
        action="version",
        help="print the version and exit",
        version=version("hutch"),
    )

    return parser


def parse_directory(value: str) -> Path:
    """
    Parse a directory path from the command line.

    Args:
        value: Path.

    Returns:
        Path.

    Raises:
        ArgumentTypeError: The path is empty or isn't a directory.
    """

    # An empty path would otherwise mean the working directory.
    if not value.strip():
        raise ArgumentTypeError("the directory can't be empty")

    path = Path(value)

    if not path.is_dir():
        raise ArgumentTypeError(f"{value!r} isn't a directory")

    return path


def parse_domain(value: str) -> str:
    """
    Parse a domain name from the command line.

    Args:
        value: Domain name.

    Returns:
        Domain name, as given.

    Raises:
        ArgumentTypeError: The domain name is empty or has an empty label, such
            as `.example.com` or `blog..example.com`.
    """

    if "" in normalize_domain(value).split("."):
        raise ArgumentTypeError(f"{value!r} isn't a domain name")

    return value


def parse_extension(value: str) -> str:
    """
    Parse a filename extension from the command line.

    Args:
        value: Filename extension, without a leading dot.

    Returns:
        Filename extension, as given.

    Raises:
        ArgumentTypeError: The extension isn't only lowercase letters and digits.
    """

    try:
        return _EXTENSION.validate_python(value)

    except ValidationError as ex:
        message = ex.errors(include_url=False)[0]["msg"]
        raise ArgumentTypeError(f"{value!r} isn't an extension. {message}") from ex
