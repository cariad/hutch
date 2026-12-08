from pathlib import Path

from mosey import Mosey

from hutch.configuration import Configuration
from hutch.exceptions import CachingNotAccountedFor
from hutch.printing import COLOR, render
from hutch.problems import caching_not_accounted_for
from hutch.reporting import print_problem

from .caching_survey import CachingSurvey

WALKER = Mosey().build()
"""
Directory walker that finds every file, hidden ones included.
"""


def check_survey(
    survey: CachingSurvey,
    directory: Path,
    configuration_path: Path,
) -> None:
    """
    Check that a survey accounts for the caching of every file it found.

    Nothing is printed when the check passes. When it doesn't, every extension found is
    listed as immutable or cached for five minutes, then the problem is printed.

    Args:
        survey: Survey.
        directory: Directory that was surveyed.
        configuration_path: Path to the configuration file to add extensions to.

    Raises:
        CachingNotAccountedFor: Files have extensions that the configuration doesn't
            account for.
    """

    if not survey.unaccounted:
        return

    print_extensions(survey)

    problem = caching_not_accounted_for(
        directory,
        survey.unaccounted,
        configuration_path,
    )

    print_problem(problem)
    raise CachingNotAccountedFor(problem)


def print_extensions(survey: CachingSurvey) -> None:
    """
    Print the extensions a survey found, by how long Hutch would cache them.

    Args:
        survey: Survey.
    """

    lists = {
        "Immutable": survey.immutable,
        "5-minute cache": survey.mutable,
    }

    for label, extensions in lists.items():
        if extensions:
            print(render(t"{label}: {extensions:extension}", COLOR), flush=True)

        else:
            print(f"{label}: none", flush=True)


def survey_caching(directory: Path, configuration: Configuration) -> CachingSurvey:
    """
    Survey how Hutch would cache the files in a directory.

    Every file in the directory and its subdirectories is surveyed, hidden ones
    included. Linked directories aren't followed. Files with no extension aren't
    surveyed.

    Args:
        directory: Directory to survey, such as a website's build directory.
        configuration: Hutch's configuration.

    Returns:
        Survey.

    Raises:
        OSError: A directory couldn't be read, so its files couldn't be found, or a file
            couldn't be checked.
    """

    found: dict[str, list[Path]] = {}

    for step in WALKER.walk(directory):
        if not step.is_file:
            continue

        # bunny.net ignores case when it matches extensions.
        extension = step.path.suffix.removeprefix(".").lower()

        if extension:
            found.setdefault(extension, []).append(Path(step.relative_as_posix))

    files = {extension: tuple(sorted(found[extension])) for extension in sorted(found)}
    immutable = configuration.get_immutable()
    mutable = configuration.get_mutable()

    found_immutable = [extension for extension in files if extension in immutable]
    found_mutable = [extension for extension in files if extension not in immutable]

    return CachingSurvey(
        immutable=tuple(found_immutable),
        mutable=tuple(found_mutable),
        unaccounted={
            extension: files[extension]
            for extension in found_mutable
            if extension not in mutable
        },
    )
