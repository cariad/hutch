from pydantic import BaseModel, ConfigDict, Field, PositiveInt

from .defaults import (
    DEFAULT_CONTENT_TYPES,
    DEFAULT_IMMUTABLE,
    DEFAULT_MAXIMUM_EDGE_RULES,
    DEFAULT_MUTABLE,
)
from .types import ContentType, Extension


class Configuration(BaseModel):
    """Hutch's configuration."""

    model_config = ConfigDict(extra="forbid")

    content_types: dict[Extension, ContentType] = Field(default_factory=dict)
    """
    Content types to serve files with, by filename extension.

    These are in addition to Hutch's default content types, and win over them.
    """

    immutable: set[Extension] | None = None
    """
    Filename extensions of immutable files, which are cached for a year.

    These replace Hutch's default extensions, which are used when this is omitted. An
    empty set means that no files are immutable.
    """

    maximum_edge_rules: PositiveInt = DEFAULT_MAXIMUM_EDGE_RULES
    """
    The most edge rules that Hutch gives a pull zone.

    A deployment that needs more edge rules stops before anything is changed.
    """

    mutable: set[Extension] | None = None
    """
    Filename extensions of mutable files, which the caching check passes.

    Mutable files are meant to be cached for five minutes. These replace Hutch's default
    extensions, which are used when this is omitted. An empty set means that no files
    are mutable.
    """

    def count_edge_rules(self) -> int:
        """
        Count the edge rules that Hutch gives a website's pull zone.

        That's two redirects, one edge rule for each content type, and two for each
        extension of immutable files.

        Returns:
            Number of edge rules.
        """

        redirects = 2
        content_types = len(self.get_content_types())
        immutable = 2 * len(self.get_immutable())

        return redirects + content_types + immutable

    def get_content_types(self) -> dict[str, str]:
        """
        Get the content types to serve files with, by filename extension.

        Returns:
            Hutch's default content types, overridden and added to by this
            configuration's, in extension order.
        """

        content_types = DEFAULT_CONTENT_TYPES | self.content_types
        return dict(sorted(content_types.items()))

    def get_immutable(self) -> list[str]:
        """
        Get the filename extensions of immutable files, which are cached for a year.

        Returns:
            This configuration's extensions, or Hutch's default extensions if it doesn't
            set them, in order.
        """

        if self.immutable is None:
            return sorted(DEFAULT_IMMUTABLE)

        return sorted(self.immutable)

    def get_mutable(self) -> list[str]:
        """
        Get the filename extensions of mutable files, which the caching check passes.

        Returns:
            This configuration's extensions, or Hutch's default extensions if it doesn't
            set them, in order.
        """

        if self.mutable is None:
            return sorted(DEFAULT_MUTABLE)

        return sorted(self.mutable)
