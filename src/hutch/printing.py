from collections.abc import Callable, Sequence
from inspect import cleandoc
from string.templatelib import Interpolation, Template

from ansiscape import bright_green, bright_red, yellow

from hutch.types import Styles

_VALUE_MARKER = "\x00"
"""Marks where a template value belongs while the template's text is dedented."""

COLOR: Styles = {
    "bad": bright_red,
    "content_type": yellow,
    "domain": yellow,
    "extension": yellow,
    "good": bright_green,
}
"""Styles that colour template values for a terminal."""


def _join(
    text: Sequence[str],
    interpolations: Sequence[Interpolation],
    styles: Styles | None,
) -> str:
    """
    Join a template's text and rendered values.

    Args:
        text: Template's text, one more than the values.
        interpolations: Template's values.
        styles: Styles to apply to values. Values aren't styled if `None`.

    Returns:
        Rendered text.
    """

    parts = [text[0]]

    for interpolation, following_text in zip(interpolations, text[1:], strict=True):
        value = interpolation.value

        if isinstance(value, Template):
            parts.append(_join(value.strings, value.interpolations, styles))

        else:
            specification = interpolation.format_spec
            styled = styles is not None and specification
            style = styles[specification] if styled else str
            parts.append(_render_value(value, style))

        parts.append(following_text)

    return "".join(parts)


def _render_value(
    value: object,
    style: Callable[[str], object],
) -> str:
    """
    Render a template value as text.

    Args:
        value: Value.
        style: Style to apply to the value, or to each item of a sequence.

    Returns:
        Rendered text.
    """

    if isinstance(value, Sequence) and not isinstance(value, str):
        return to_list([style(str(item)) for item in value])

    return str(style(str(value)))


def render(template: Template, styles: Styles | None = None) -> str:
    """
    Render a template string as text.

    A value's format specification names its style, so `{name:bold}` renders the value
    of `name` with `styles["bold"]`. Values without a format specification are never
    styled.

    A sequence value (other than a string) renders as a list such as "a, b, and c", with
    each item styled on its own.

    A template value renders with the same styles, and keeps its indentation.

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

    return _join(
        text,
        template.interpolations,
        styles,
    )


def to_list(items: Sequence[object]) -> str:
    """
    Join items into a list such as "a, b, and c".

    Args:
        items: Items.

    Returns:
        List, or an empty string if there are no items.
    """

    items = [str(i) for i in items]

    match len(items):
        case 0:
            return ""

        case 1:
            return items[0]

        case 2:
            return " and ".join(items)

        case _:
            return f"{', '.join(items[:-1])}, and {items[-1]}"
