from re import fullmatch, search
from typing import Annotated

from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

from hutch.extensions import is_extension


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


ContentType = Annotated[str, AfterValidator(_check_content_type)]
"""Content type, such as `font/ttf`."""

Extension = Annotated[str, AfterValidator(_check_extension)]
"""Filename extension without a leading dot, such as `ttf`."""
