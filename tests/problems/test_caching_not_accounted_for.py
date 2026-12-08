from pathlib import Path

from hutch.printing import render
from hutch.problems import caching_not_accounted_for


def test_explanation() -> None:
    """Test that `caching_not_accounted_for` lists at most three files per extension."""

    problem = caching_not_accounted_for(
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
        Path("site.hutch.json"),
    )

    explanation = render(problem.explanation)

    expected = (
        "Hutch's configuration doesn't account for the extensions of these files in "
        "build, so bunny.net would cache them for five minutes, and Hutch can't "
        "tell whether you mean that:\n"
        "\n"
        "  html: 404.html, about/index.html, blog/index.html, and 2 more\n"
        "  png: images/cat.png"
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `caching_not_accounted_for` describes resolving one extension."""

    problem = caching_not_accounted_for(
        Path("build"),
        {
            "png": (Path("images/cat.png"),),
        },
        Path("site.hutch.json"),
    )

    resolution = render(problem.resolution)

    expected = (
        "1. If the files with the extension png never change, add the extension to "
        "immutable in site.hutch.json, then deploy your website. A changed "
        "immutable file needs a new filename, because browsers keep the old one, "
        "and a query string doesn't help. Each immutable extension needs two edge "
        "rules.\n"
        "2. Otherwise, add the extension to mutable in site.hutch.json.\n"
        "3. Run the check again."
    )

    assert resolution == expected


def test_resolution__invalid_extensions() -> None:
    """Test that `caching_not_accounted_for` says to rename invalid extensions."""

    problem = caching_not_accounted_for(
        Path("build"),
        {
            "html~": (Path("index.html~"),),
            "png": (Path("images/cat.png"),),
            "webm": (Path("video.webm"),),
        },
        Path("site.hutch.json"),
    )

    resolution = render(problem.resolution)

    expected = (
        "1. Rename the files with the extension html~. Hutch's configuration can "
        "only list extensions of the letters a to z and the digits 0 to 9.\n"
        "2. If the files with the extensions png and webm never change, add the "
        "extensions to immutable in site.hutch.json, then deploy your website. A "
        "changed immutable file needs a new filename, because browsers keep the old "
        "one, and a query string doesn't help. Each immutable extension needs two "
        "edge rules.\n"
        "3. Otherwise, add the extensions to mutable in site.hutch.json.\n"
        "4. Run the check again."
    )

    assert resolution == expected


def test_resolution__only_invalid_extensions() -> None:
    """Test that `caching_not_accounted_for` says only to rename invalid extensions."""

    problem = caching_not_accounted_for(
        Path("build"),
        {
            "c++": (Path("main.c++"),),
            "html~": (Path("index.html~"),),
        },
        Path("site.hutch.json"),
    )

    resolution = render(problem.resolution)

    expected = (
        "1. Rename the files with the extensions c++ and html~. Hutch's "
        "configuration can only list extensions of the letters a to z and the digits "
        "0 to 9.\n"
        "2. Run the check again."
    )

    assert resolution == expected
