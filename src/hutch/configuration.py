from pathlib import Path
from re import fullmatch, search
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PositiveInt
from pydantic_core import PydanticCustomError

CONFIGURATION_PATH = Path("hutch.json")
"""Path to the configuration file, relative to the working directory."""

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

DEFAULT_MAXIMUM_EDGE_RULES = 50
"""
The most edge rules that Hutch gives a pull zone by default.

This is bunny.net's default limit on edge rules per pull zone, as listed at
https://bunny.net/docs/cdn/limits on 2026-12-06. bunny.net's support can raise
an account's limit.
"""


def _check_content_type(content_type: str) -> str:
    """
    Check that a content type is a valid `type/subtype` header value.

    Args:
        content_type: Content type, optionally with parameters such as
            `; charset=utf-8`.

    Returns:
        Content type.

    Raises:
        PydanticCustomError: The content type is invalid.
    """

    # HTTP header values can contain tabs but no other control characters.
    if search(r"[\x00-\x08\x0a-\x1f\x7f]", content_type):
        raise PydanticCustomError(
            "content_type",
            "Content types must not contain control characters",
        )

    # Types and subtypes are HTTP tokens (RFC 9110, section 5.6.2).
    token = r"[!#$%&'*+.^_`|~0-9A-Za-z-]+"

    if not fullmatch(rf"{token}/{token}([ \t]*;.*)?", content_type):
        raise PydanticCustomError(
            "content_type",
            "Content types must look like type/subtype, such as font/ttf",
        )

    return content_type


def _check_extension(extension: str) -> str:
    """
    Check that a filename extension is only lowercase letters and digits.

    Args:
        extension: Filename extension, without a leading dot.

    Returns:
        Filename extension.

    Raises:
        PydanticCustomError: The extension isn't only lowercase letters and digits.
    """

    if not is_extension(extension):
        raise PydanticCustomError(
            "extension",
            "Extensions must be lowercase letters and digits, without a leading dot",
        )

    return extension


def is_extension(value: str) -> bool:
    """
    Check whether a value can be a filename extension in Hutch's configuration.

    Args:
        value: Value.

    Returns:
        Whether the value is only lowercase letters and digits.
    """

    return fullmatch(r"[0-9a-z]+", value) is not None


ContentType = Annotated[str, AfterValidator(_check_content_type)]
"""Content type, such as `font/ttf`."""

Extension = Annotated[str, AfterValidator(_check_extension)]
"""Filename extension without a leading dot, such as `ttf`."""


class Configuration(BaseModel):
    """Hutch's configuration."""

    model_config = ConfigDict(extra="forbid")

    content_types: dict[Extension, ContentType] = Field(default_factory=dict)
    """
    Content types to serve files with, by filename extension.

    These are in addition to `DEFAULT_CONTENT_TYPES`, and win over them.
    """

    immutable: set[Extension] = Field(default_factory=set)
    """
    Filename extensions of immutable files, which are cached for a year.

    These are in addition to `DEFAULT_IMMUTABLE`.
    """

    maximum_edge_rules: PositiveInt = DEFAULT_MAXIMUM_EDGE_RULES
    """
    The most edge rules that Hutch gives a pull zone.

    A deployment that needs more edge rules stops before anything is changed.
    """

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
            Hutch's default extensions and this configuration's, in order.
        """

        return sorted(DEFAULT_IMMUTABLE | self.immutable)


def load_config(path: Path = CONFIGURATION_PATH) -> Configuration:
    """
    Load Hutch's configuration from a JSON file.

    Args:
        path: Path to the configuration file.

    Returns:
        Configuration, or the default configuration if the file doesn't exist.

    Raises:
        OSError: The file exists but couldn't be read.
        ValidationError: The file isn't UTF-8 JSON, or doesn't describe a
            configuration.
    """

    try:
        # Pydantic decodes the bytes itself, so a file that isn't UTF-8 fails
        # validation instead of raising a decoding error.
        json = path.read_bytes()

    except FileNotFoundError:
        return Configuration()

    return Configuration.model_validate_json(json)
