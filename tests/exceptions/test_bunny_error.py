from pytest import mark

from hutch.exceptions import BunnyError


@mark.parametrize(
    ("template", "values", "expected"),
    [
        (
            "Requested page %d but got page %s",
            (2, "one"),
            "Requested page 2 but got page one",
        ),
        (
            # Values containing `%` aren't formatted again.
            "Response: %s",
            ("100% wrong",),
            "Response: 100% wrong",
        ),
        (
            # Without values, the template is used as-is.
            "Something went 100% wrong",
            (),
            "Something went 100% wrong",
        ),
    ],
)
def test_message(template: str, values: tuple[object, ...], expected: str) -> None:
    """Test that `BunnyError` formats its values into its template."""

    assert str(BunnyError(template, *values)) == expected
