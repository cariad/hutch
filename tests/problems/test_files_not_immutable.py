from pathlib import Path

from hutch.printing import render
from hutch.problems import files_not_immutable


def test_explanation() -> None:
    """Test that `files_not_immutable` lists at most three files of each extension."""

    problem = files_not_immutable(
        Path("build"),
        {
            "html": (
                Path("404.html"),
                Path("about/index.html"),
                Path("blog/index.html"),
                Path("index.html"),
                Path("tags/index.html"),
            ),
            "png": (Path("images/cat.png"),),
        },
    )

    explanation = render(problem.explanation)

    expected = (
        "Hutch doesn't treat the extensions of these files in build as immutable, "
        "so bunny.net would cache them for five minutes, and browsers would ask "
        "bunny.net for a fresh copy every time:\n"
        "\n"
        "  html: 404.html, about/index.html, blog/index.html, and 2 more\n"
        "  png: images/cat.png"
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `files_not_immutable` describes the resolution for one extension."""

    problem = files_not_immutable(
        Path("build"),
        {
            "png": (Path("images/cat.png"),),
        },
    )

    resolution = render(problem.resolution)

    expected = (
        "1. If the files with the extension png never change, add the extension to "
        "immutable in hutch.json, then deploy your website. A changed immutable "
        "file needs a new filename, because browsers keep the old one, and a query "
        "string doesn't help. Each immutable extension needs two edge rules.\n"
        "2. Otherwise, ignore the extension with --ignore.\n"
        "3. Run the check again."
    )

    assert resolution == expected


def test_resolution__invalid_extensions() -> None:
    """Test that `files_not_immutable` says to rename files whose extensions can't be configured."""

    problem = files_not_immutable(
        Path("build"),
        {
            "html~": (Path("index.html~"),),
            "png": (Path("images/cat.png"),),
            "webm": (Path("video.webm"),),
        },
    )

    resolution = render(problem.resolution)

    expected = (
        "1. Rename the files with the extension html~. Hutch can only cache or "
        "ignore extensions of the letters a to z and the digits 0 to 9.\n"
        "2. If the files with the extensions png and webm never change, add the "
        "extensions to immutable in hutch.json, then deploy your website. A changed "
        "immutable file needs a new filename, because browsers keep the old one, "
        "and a query string doesn't help. Each immutable extension needs two edge "
        "rules.\n"
        "3. Otherwise, ignore the extensions with --ignore.\n"
        "4. Run the check again."
    )

    assert resolution == expected


def test_resolution__only_invalid_extensions() -> None:
    """Test that `files_not_immutable` only says to rename files when no extension can be configured."""

    problem = files_not_immutable(
        Path("build"),
        {
            "c++": (Path("main.c++"),),
            "html~": (Path("index.html~"),),
        },
    )

    resolution = render(problem.resolution)

    expected = (
        "1. Rename the files with the extensions c++ and html~. Hutch can only "
        "cache or ignore extensions of the letters a to z and the digits 0 to 9.\n"
        "2. Run the check again."
    )

    assert resolution == expected
