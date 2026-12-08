from pytest import mark

from hutch.extensions import is_extension


@mark.parametrize(
    "value",
    [
        "",
        ".css",
        "c++",
        "café",
        "CSS",
        "html~",
        "tar.gz",
    ],
)
def test_is_extension__invalid(value: str) -> None:
    """Test that `is_extension` rejects anything but lowercase letters and digits."""

    assert not is_extension(value)


@mark.parametrize(
    "value",
    [
        "css",
        "mp4",
        "woff2",
    ],
)
def test_is_extension__valid(value: str) -> None:
    """Test that `is_extension` accepts lowercase letters and digits."""

    assert is_extension(value)
