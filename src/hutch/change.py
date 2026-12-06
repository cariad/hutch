from enum import StrEnum


class Change(StrEnum):
    """A kind of change that a deployment makes to a website."""

    CREATE = "create"
    """The change creates something that doesn't exist."""

    REMOVE = "remove"
    """The change removes something that isn't wanted."""

    UPDATE = "update"
    """The change updates something that exists but isn't right."""
