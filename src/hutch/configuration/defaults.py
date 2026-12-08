from pathlib import Path

CONFIGURATION_DIRECTORIES = (
    Path(),
    Path(".config"),
    Path("~"),
)
"""
Directories that Hutch looks for a configuration file in, in order of priority.

Relative directories are relative to the working directory, and `~` is the home
directory. Every configuration filename is tried in a directory before the next
directory is.
"""

CONFIGURATION_FILENAMES = (
    "hutch.json",
    ".hutch.json",
)
"""Filenames that Hutch looks for a configuration file by, in order of priority."""

CONFIGURATION_PATH = Path("hutch.json")
"""
Path that `--init` writes a configuration file to by default, and that problems name
when no configuration file was found. It's relative to the working directory.
"""

DEFAULT_CONTENT_TYPES = {
    "webmanifest": "application/manifest+json",
}
"""Content types that Hutch serves files with by default, by filename extension."""

DEFAULT_IMMUTABLE = {
    "css",
    "webp",
    "woff2",
}
"""
Filename extensions of files that Hutch treats as immutable by default.

Immutable files are cached for a year.
"""

DEFAULT_MUTABLE = {
    "html",
    "ico",
    "xml",
}
"""
Filename extensions of files that Hutch treats as mutable by default.

Mutable files keep their addresses when they change, such as pages, feeds, sitemaps and
favicons, so they're meant to be cached for five minutes.
"""

DEFAULT_MAXIMUM_EDGE_RULES = 50
"""
The most edge rules that Hutch gives a pull zone by default.

This is bunny.net's default limit on edge rules per pull zone, as listed at
https://bunny.net/docs/cdn/limits on 2026-12-06. bunny.net's support can raise an
account's limit.
"""
