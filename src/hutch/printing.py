from inspect import cleandoc
from string.templatelib import Template

from ansiscape import yellow

from hutch.types import Styles

_VALUE_MARKER = "\x00"
"""Marks where a template value belongs while the template's text is dedented."""

COLOR: Styles = {
    "domain": yellow,
}
"""Styles that colour template values for a terminal."""


def render(template: Template, styles: Styles | None = None) -> str:
    """
    Render a template string as text.

    A value's format specification names its style, so `{name:bold}` renders
    the value of `name` with `styles["bold"]`. Values without a format
    specification are never styled.

    The template's indentation, and any blank lines around it, are removed.

    Args:
        template: Template string.
        styles: Styles to apply to values. Values aren't styled if omitted.

    Returns:
        Rendered text.

    Raises:
        KeyError: A value's format specification isn't in `styles`.
    """

    marked = _VALUE_MARKER.join(template.strings)
    dedented = cleandoc(marked)
    text = dedented.split(_VALUE_MARKER)
    parts = [text[0]]

    for interpolation, following_text in zip(
        template.interpolations,
        text[1:],
        strict=True,
    ):
        specification = interpolation.format_spec
        style = styles[specification] if styles is not None and specification else str

        parts.append(str(style(str(interpolation.value))))
        parts.append(following_text)

    return "".join(parts)
