from collections.abc import Mapping, Sequence
from pathlib import Path
from string.templatelib import Template

from hutch.configuration import CONFIGURATION_PATH, is_extension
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


def _list_files(files: Sequence[Path]) -> str:
    """
    List some files, and say how many more there are.

    Args:
        files: Files.

    Returns:
        List, such as "a.png, b.png, c.png, and 2 more".
    """

    named = [path.as_posix() for path in files[:MOST_FILES_PER_EXTENSION]]
    more = len(files) - len(named)

    if more:
        named.append(f"{more} more")

    return to_list(named)


def _number_steps(steps: Sequence[Template]) -> Template:
    """
    Number steps, one to a line.

    Args:
        steps: Steps.

    Returns:
        Numbered steps.
    """

    numbered = t""

    for number, step in enumerate(steps, start=1):
        separator = "\n" if number > 1 else ""
        numbered += t"{separator}{number}. " + step

    return numbered


def files_not_immutable(
    directory: Path,
    files: Mapping[str, Sequence[Path]],
) -> Problem:
    """
    Make the problem of files that Hutch wouldn't cache for a year.

    Args:
        directory: Directory that was checked.
        files: Files that Hutch wouldn't cache for a year, relative to the
            directory, by their filename extension.

    Returns:
        Problem.
    """

    directory_name = str(directory)
    path = str(CONFIGURATION_PATH)

    listing = "\n".join(
        f"  {extension}: {_list_files(paths)}"
        for extension, paths in sorted(files.items())
    )

    invalid = [extension for extension in sorted(files) if not is_extension(extension)]
    valid = [extension for extension in sorted(files) if is_extension(extension)]

    steps: list[Template] = []

    if invalid:
        word = _describe_extensions(invalid)

        steps.append(
            t"Rename the files with the {word} {invalid:bad}. Hutch can only cache "
            t"or ignore extensions of the letters a to z and the digits 0 to 9.",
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

        steps.append(t"Otherwise, ignore the {word} with --ignore.")

    steps.append(t"Run the check again.")

    return Problem(
        exit_code=ReturnCode.FILES_NOT_IMMUTABLE,
        explanation=t"""
            Hutch doesn't treat the extensions of these files in {directory_name:bad} as immutable, so bunny.net would cache them for five minutes, and browsers would ask bunny.net for a fresh copy every time:

            {listing}
        """,
        resolution=_number_steps(steps),
        slug=ProblemSlug.FILES_NOT_IMMUTABLE,
    )
