from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CachingSurvey:
    """How Hutch would cache the files in a directory, by filename extension."""

    immutable: tuple[str, ...]
    """Extensions found that are immutable, so cached for a year, in order."""

    mutable: tuple[str, ...]
    """Extensions found that are mutable, so cached for five minutes, in order."""

    unaccounted: dict[str, tuple[Path, ...]]
    """
    Files with extensions that the configuration doesn't account for.

    The files are relative to the directory, in order, by their extension, in extension
    order.
    """
