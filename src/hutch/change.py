from enum import StrEnum


class Change(StrEnum):
    """A kind of change that a step makes to a website."""

    CREATE = "create"
    """The step creates something that doesn't exist."""

    REMOVE = "remove"
    """The step removes something that isn't wanted."""

    UPDATE = "update"
    """The step updates something that exists but isn't right."""
