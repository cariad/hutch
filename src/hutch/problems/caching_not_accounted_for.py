from collections.abc import Mapping, Sequence
from pathlib import Path
from string.templatelib import Template

from hutch.extensions import is_extension
from hutch.printing import to_list
from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode

MOST_FILES_PER_EXTENSION = 3
"""The most files that the problem names for each extension."""


def _describe_extensions(extensions: Sequence[str]) -> str:
    """
    Choose the word for one extension or more.

    Args:
        extensions: Extensions.

    Returns:
        "extension" or "extensions".
    """

    return "extension" if len(extensions) == 1 else "extensions"


def caching_not_accounted_for(
    directory: Path,
    files: Mapping[str, Sequence[Path]],
    configuration_path: Path,
) -> Problem:
    """
    Make the problem of files that the configuration doesn't account for.

    Args:
        directory: Directory that was checked.
        files: Files with extensions that the configuration doesn't account for,
            relative to the directory, by their filename extension.
        configuration_path: Path to the configuration file to add the extensions to.

    Returns:
        Problem.
    """

    directory_name = str(directory)
    path = str(configuration_path)

    listing = t""

    for number, (extension, paths) in enumerate(sorted(files.items())):
        named = [path.as_posix() for path in paths[:MOST_FILES_PER_EXTENSION]]
        more = len(paths) - len(named)

        if more:
            named.append(f"{more} more")

        separator = "\n" if number else ""
        names = to_list(named)
        listing += t"{separator}  {extension:extension}: {names}"

    invalid = [extension for extension in sorted(files) if not is_extension(extension)]
    valid = [extension for extension in sorted(files) if is_extension(extension)]

    steps: list[Template] = []

    if invalid:
        word = _describe_extensions(invalid)

        steps.append(
            t"Rename the files with the {word} {invalid:extension}. Hutch's "
            t"configuration can only list extensions of the letters a to z and "
            t"the digits 0 to 9.",
        )

    if valid:
        word = _describe_extensions(valid)

        steps.append(
            t"If the files with the {word} {valid:extension} never change, add "
            t"the {word} to immutable in {path:bad}, then deploy your website. A "
            t"changed immutable file needs a new filename, because browsers keep "
            t"the old one, and a query string doesn't help. Each immutable "
            t"extension needs two edge rules.",
        )

        steps.append(t"Otherwise, add the {word} to mutable in {path:bad}.")

    steps.append(t"Run the check again.")

    resolution = t""

    for number, step in enumerate(steps, start=1):
        separator = "\n" if number > 1 else ""
        resolution += t"{separator}{number}. " + step

    return Problem(
        exit_code=ReturnCode.CACHING_NOT_ACCOUNTED_FOR,
        explanation=t"""
            Hutch's configuration doesn't account for the extensions of these files in {directory_name:bad}, so bunny.net would cache them for five minutes, and Hutch can't tell whether you mean that:

            {listing}
        """,
        resolution=resolution,
        slug=ProblemSlug.CACHING_NOT_ACCOUNTED_FOR,
    )
