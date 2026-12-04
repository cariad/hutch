from pytest import mark

from hutch.bunny import Bunny


@mark.parametrize(
    ("path", "expected"),
    [
        (
            (),
            "https://api.bunny.net/",
        ),
        (
            ("dnszone",),
            "https://api.bunny.net/dnszone",
        ),
        (
            ("dnszone", "123"),
            "https://api.bunny.net/dnszone/123",
        ),
        (
            ("/dnszone/", "/123/"),
            "https://api.bunny.net/dnszone/123",
        ),
        (
            ("dnszone/123", "records"),
            "https://api.bunny.net/dnszone/123/records",
        ),
    ],
)
def test_make_url(
    bunny: Bunny,
    path: tuple[str, ...],
    expected: str,
) -> None:
    """Test that `make_url` joins path segments into a fully-qualified URL."""

    assert bunny.make_url(*path) == expected
