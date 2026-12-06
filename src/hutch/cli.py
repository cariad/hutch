import sys
from argparse import ArgumentParser, ArgumentTypeError
from collections.abc import Sequence
from importlib.metadata import version
from logging import DEBUG, basicConfig

from ansiscape import yellow

from hutch.bunny import Bunny
from hutch.domains import normalize_domain
from hutch.exceptions import BunnyError, NoApiKey, StepFailed
from hutch.handle import handle
from hutch.request import Request
from hutch.return_code import ReturnCode
from hutch.step import print_fail, print_problem
from hutch.verb import Verb


def main(args: Sequence[str] | None = None) -> ReturnCode:
    """
    Run the `hutch` command and return its exit code.

    Args:
        args: Command line arguments.

    Returns:
        Exit code.
    """

    parsed = make_parser().parse_args(args)

    if parsed.debug:
        basicConfig(level=DEBUG)

    request = Request(
        domain=parsed.domain,
        verb=Verb(parsed.verb),
    )

    try:
        bunny = Bunny()

    except NoApiKey:
        print(
            f"No API key at {yellow('BUNNY_API_KEY')}.",
            file=sys.stderr,
        )

        return ReturnCode.NO_API_KEY

    try:
        return handle(bunny, request)

    except BunnyError as ex:
        print_fail()
        print(str(ex), file=sys.stderr)
        return ReturnCode.UNHANDLED_ERROR

    except StepFailed as ex:
        print_fail()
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

    parser.add_argument(
        "verb",
        choices=[verb.value for verb in Verb],
        help="action",
    )

    parser.add_argument(
        "domain",
        help="website domain",
        type=parse_domain,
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
