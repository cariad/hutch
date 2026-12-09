from pytest import mark, raises

from hutch.printing import render, to_list
from hutch.types import Styles


def test_render__dedents() -> None:
    """Test that `render` removes a template's indentation and blank edges."""

    domain = "cariad.engineering"

    template = t"""
        {domain} has a problem.

          This line is indented.
    """

    expected = "cariad.engineering has a problem.\n\n  This line is indented."

    assert render(template) == expected


def test_render__empty_styles() -> None:
    """Test that `render` rejects any format specification when styles are empty."""

    domain = "cariad.engineering"

    with raises(KeyError):
        render(t"Checking {domain:quiet}.", {})


def test_render__many_line_value() -> None:
    """Test that a value with many lines doesn't change the indentation."""

    steps = "1. Stop.\n2. Start."

    template = t"""
        Try these:

        {steps}
    """

    expected = "Try these:\n\n1. Stop.\n2. Start."

    assert render(template) == expected


def test_render__nested_template(styles: Styles) -> None:
    """Test that `render` styles a nested template and keeps its indentation."""

    domain = "cariad.engineering"
    verb = "deploy"
    nested = t"  {verb:starred}\n  {domain:loud}"

    template = t"""
        Try these:

        {nested}
    """

    expected = "Try these:\n\n  *deploy*\n  CARIAD.ENGINEERING"

    assert render(template, styles) == expected


def test_render__no_format_specification(styles: Styles) -> None:
    """Test that `render` doesn't style a value without a format specification."""

    domain = "cariad.engineering"

    assert render(t"Checking {domain}.", styles) == "Checking cariad.engineering."


def test_render__no_styles() -> None:
    """Test that `render` ignores format specifications when there are no styles."""

    domain = "cariad.engineering"

    assert render(t"Checking {domain:loud}.") == "Checking cariad.engineering."


def test_render__sequence(styles: Styles) -> None:
    """
    Test that `render` renders a sequence as a list.

    It styles each item but not the joins between them.
    """

    nameservers = (
        "coco.bunny.net",
        "kiki.bunny.net",
        "momo.bunny.net",
    )

    rendered = render(t"Use {nameservers:starred}.", styles)

    expected = "Use *coco.bunny.net*, *kiki.bunny.net*, and *momo.bunny.net*."

    assert rendered == expected


def test_render__styles(styles: Styles) -> None:
    """Test that `render` styles each value by its format specification."""

    domain = "cariad.engineering"
    verb = "deploy"

    template = t"Run {verb:starred} on {domain:loud}."

    assert render(template, styles) == "Run *deploy* on CARIAD.ENGINEERING."


def test_render__unknown_style(styles: Styles) -> None:
    """Test that `render` rejects a format specification that isn't a style."""

    domain = "cariad.engineering"

    with raises(KeyError):
        render(t"Checking {domain:quiet}.", styles)


@mark.parametrize(
    ("items", "expected"),
    [
        (
            [],
            "",
        ),
        (
            ["coco"],
            "coco",
        ),
        (
            ["coco", "kiki"],
            "coco and kiki",
        ),
        (
            ["coco", "kiki", "momo"],
            "coco, kiki, and momo",
        ),
        (
            ["coco", "kiki", "momo", "zuzu"],
            "coco, kiki, momo, and zuzu",
        ),
    ],
)
def test_to_list(items: list[str], expected: str) -> None:
    """Test that `to_list` joins items into a list."""

    joined = to_list(items)

    assert joined == expected
