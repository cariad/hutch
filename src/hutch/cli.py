import sys
from argparse import ArgumentParser, ArgumentTypeError
from collections.abc import Sequence
from importlib.metadata import version
from logging import DEBUG, basicConfig
from pathlib import Path

from ansiscape import yellow

from hutch.bunny import Bunny
from hutch.caching import check_survey, print_extensions, survey_caching
from hutch.configuration import (
    CONFIGURATION_PATH,
    initialize_configuration,
    load_configuration,
)
from hutch.domains import normalize_domain
from hutch.exceptions import BunnyError, NoApiKey, ProblemFound
from hutch.handle import handle
from hutch.hutch import Hutch
from hutch.printing import COLOR, render
from hutch.reporting import print_problem
from hutch.return_code import ReturnCode


def check_caching(directory: Path, configuration_path: Path | None) -> ReturnCode:
    """
    Check that every file in a directory is cached as intended, and say so.

    Every extension found is listed as immutable or cached for five minutes. The lists
    are printed last when the check passes, and before the problem when it doesn't.

    Args:
        directory: Directory to check, such as a website's build directory.
        configuration_path: Path to the configuration file. `hutch.json` in the working
            directory is loaded if omitted, and Hutch's defaults are used if that
            doesn't exist.

    Returns:
        Shell return code.
    """

    try:
        hutch = Hutch(config_file=configuration_path)

        if hutch.config_file.is_file():
            path = str(hutch.config_file)

            print(
                render(t"Read Hutch's configuration from {path:good}.", COLOR),
                flush=True,
            )

        survey = survey_caching(directory, hutch.configuration)
        check_survey(survey, directory, hutch.config_file)

    except OSError as ex:
        print(f"Couldn't check every file: {ex}", file=sys.stderr)
        return ReturnCode.UNHANDLED_ERROR

    except ProblemFound as ex:
        # Hutch has already printed the problem.
        return ex.problem.exit_code

    directory_name = str(directory)

    print(
        render(
            t"Hutch would cache every file in {directory_name:good} for a year, "
            t"except files with no extension or a mutable extension.",
            COLOR,
        ),
    )

    print_extensions(survey)

    return ReturnCode.SUCCESS


def init(path: Path) -> ReturnCode:
    """
    Write a configuration file that lists Hutch's defaults, and say so.

    Args:
        path: Path to write the configuration file to.

    Returns:
        Shell return code.
    """

    name = str(path)

    try:
        initialize_configuration(path)

    except FileExistsError:
        print(render(t"{name:bad} already exists.", COLOR), file=sys.stderr)
        return ReturnCode.CONFIGURATION_FILE_EXISTS

    print(render(t"Wrote Hutch's default configuration to {name:good}.", COLOR))
    return ReturnCode.SUCCESS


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

    if parsed.debug:
        basicConfig(level=DEBUG)

    if parsed.check_caching is not None:
        return check_caching(parsed.check_caching, parsed.config)

    if parsed.init is not None:
        return init(parsed.init)

    try:
        bunny = Bunny()
        configuration = load_configuration(parsed.config)

        return handle(
            bunny,
            parsed.domain,
            configuration,
        )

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
        "--check-caching",
        help="check that every file in a directory is cached as intended",
        metavar="DIRECTORY",
        type=parse_directory,
    )

    command.add_argument(
        "--init",
        const=CONFIGURATION_PATH,
        help="write a configuration file with Hutch's defaults, to hutch.json if omitted",
        metavar="FILE",
        nargs="?",
        type=Path,
    )

    parser.add_argument(
        "--config",
        help="path to the configuration file, instead of hutch.json",
        metavar="FILE",
        type=parse_file,
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="log debug messages",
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
        ArgumentTypeError: The domain name is empty or has an empty label, such as
            `.example.com` or `blog..example.com`.
    """

    if "" in normalize_domain(value).split("."):
        raise ArgumentTypeError(f"{value!r} isn't a domain name")

    return value


def parse_file(value: str) -> Path:
    """
    Parse a file path from the command line.

    Args:
        value: Path.

    Returns:
        Path.

    Raises:
        ArgumentTypeError: The path isn't a file.
    """

    path = Path(value)

    if not path.is_file():
        raise ArgumentTypeError(f"{value!r} isn't a file")

    return path
