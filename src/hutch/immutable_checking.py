import sys
from collections.abc import Collection, Sequence
from pathlib import Path

from hutch.configuration import CONFIGURATION_PATH
from hutch.exceptions import ProblemFound
from hutch.loading import load_configuration
from hutch.printing import COLOR, render
from hutch.problems import files_not_immutable
from hutch.return_code import ReturnCode

DEFAULT_IGNORE = {
    "html",
    "ico",
    "xml",
}
"""
Filename extensions of files that the immutability check always ignores.

These files keep their addresses when they change, such as pages, feeds,
sitemaps and favicons, so they're meant to be cached for five minutes.
"""


def _print_extensions(label: str, extensions: Sequence[str]) -> None:
    """
    Print a labelled list of extensions, or "none" if there are none.

    Args:
        label: Label, such as "Immutable".
        extensions: Extensions.
    """

    if extensions:
        print(render(t"{label}: {extensions:extension}", COLOR), flush=True)

    else:
        print(f"{label}: none", flush=True)


def _raise(error: OSError) -> None:
    """
    Raise an error from walking a directory, rather than skip what it couldn't read.

    Args:
        error: Error.

    Raises:
        OSError: Always.
    """

    raise error


def check_immutable(directory: Path, ignore: Collection[str]) -> ReturnCode:
    """
    Check that Hutch would cache every file in a directory for a year.

    Files with no extension, and files with an ignored extension, pass.

    Every extension found is listed as immutable or cached for five minutes.
    The lists are printed last when the check passes, and before the problem
    when it doesn't.

    Args:
        directory: Directory to check, such as a website's build directory.
        ignore: Filename extensions to ignore, without leading dots. These are
            in addition to `DEFAULT_IGNORE`.

    Returns:
        Shell return code.

    Raises:
        ProblemFound: The configuration can't be used, or Hutch wouldn't cache
            some files for a year.
    """

    configuration = load_configuration()

    if CONFIGURATION_PATH.is_file():
        path = str(CONFIGURATION_PATH)

        print(
            render(t"Read Hutch's configuration from {path:good}.", COLOR),
            flush=True,
        )

    try:
        files = find_files(directory)

    except OSError as ex:
        print(f"Couldn't check every file: {ex}", file=sys.stderr)
        return ReturnCode.UNHANDLED_ERROR

    immutable = configuration.get_immutable()
    ignored = DEFAULT_IGNORE | set(ignore)

    found_immutable = [extension for extension in files if extension in immutable]
    found_mutable = [extension for extension in files if extension not in immutable]

    not_immutable = {
        extension: files[extension]
        for extension in found_mutable
        if extension not in ignored
    }

    if not_immutable:
        _print_extensions("Immutable", found_immutable)
        _print_extensions("5-minute cache", found_mutable)
        raise ProblemFound(files_not_immutable(directory, not_immutable))

    directory_name = str(directory)

    print(
        render(
            t"Hutch would cache every file in {directory_name:good} for a year, "
            t"except files with no extension or an ignored extension.",
            COLOR,
        ),
    )

    _print_extensions("Immutable", found_immutable)
    _print_extensions("5-minute cache", found_mutable)

    return ReturnCode.SUCCESS


def find_files(directory: Path) -> dict[str, tuple[Path, ...]]:
    """
    Find the files in a directory that have filename extensions.

    Every file in the directory and its subdirectories is found, hidden ones
    included. Linked directories aren't followed. Files with no extension
    aren't found.

    Args:
        directory: Directory.

    Returns:
        Files relative to the directory, in order, by their filename extension,
        in extension order.

    Raises:
        OSError: A directory couldn't be read, so its files couldn't be found.
    """

    found: dict[str, list[Path]] = {}

    for parent, _, names in directory.walk(on_error=_raise):
        for name in names:
            path = parent / name

            # Skip links to nothing.
            if not path.is_file():
                continue

            extension = get_extension(path)

            if extension is None:
                continue

            found.setdefault(extension, []).append(path.relative_to(directory))

    return {extension: tuple(sorted(found[extension])) for extension in sorted(found)}


def get_extension(path: Path) -> str | None:
    """
    Get a file's extension, as bunny.net matches it.

    bunny.net ignores case when it matches extensions, so the extension is
    lowercase.

    Args:
        path: Path to a file.

    Returns:
        Extension, without a leading dot, or `None` if the file has no
        extension.
    """

    return path.suffix.removeprefix(".").lower() or None
