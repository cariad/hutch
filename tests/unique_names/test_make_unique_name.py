from datetime import datetime

from pytest import mark, param

from hutch.unique_names import is_unique_name, make_unique_name


@mark.parametrize(
    ("domain", "now", "expected"),
    [
        param(
            "cariad.engineering",
            datetime(2026, 12, 5, 12, 34, 56),
            "cariad-engineering-20261205123456",
            id="domain",
        ),
        param(
            "cariad-engineering.dev",
            datetime(2026, 12, 5, 12, 34, 56),
            "cariad--engineering-dev-20261205123456",
            id="hyphenated domain",
        ),
        param(
            "abcdefghij.abcdefghij.abcdefghij.abcdefghij.abcde",
            datetime(2026, 12, 5, 12, 34, 56),
            "abcdefghij-abcdefghij-abcdefghij-abcdef-0af73ca1-20261205123456",
            id="long domain",
        ),
        param(
            "Abcdefghij.Abcdefghij.Abcdefghij.Abcdefghij.Abcde.",
            datetime(2026, 12, 5, 12, 34, 56),
            "abcdefghij-abcdefghij-abcdefghij-abcdef-0af73ca1-20261205123456",
            id="long unnormalised domain",
        ),
        param(
            "abcdefghij.abcdefghij.abcdefghij.abcdefghij.abc",
            datetime(2026, 12, 5, 12, 34, 56),
            "abcdefghij-abcdefghij-abcdefghij-abcdefghij-abc-20261205123456",
            id="longest unshortened domain",
        ),
        param(
            "abcdefghij.abcdefghij.abcdefghij.abcdefghij.abcd",
            datetime(2026, 12, 5, 12, 34, 56),
            "abcdefghij-abcdefghij-abcdefghij-abcdef-0d2d1879-20261205123456",
            id="shortest shortened domain",
        ),
        param(
            "cariad.engineering",
            datetime(2026, 1, 2, 3, 4, 5, 678),
            "cariad-engineering-20260102030405",
            id="padded timestamp",
        ),
        param(
            "www.cariad.engineering",
            datetime(2026, 12, 5, 12, 34, 56),
            "www-cariad-engineering-20261205123456",
            id="subdomain",
        ),
        param(
            "Cariad.Engineering.",
            datetime(2026, 12, 5, 12, 34, 56),
            "cariad-engineering-20261205123456",
            id="unnormalised domain",
        ),
    ],
)
def test_make_unique_name(domain: str, expected: str, now: datetime) -> None:
    """
    Test that `make_unique_name` joins the domain to a timestamp.

    Dots in the domain become hyphens.
    """

    name = make_unique_name(domain, now)

    assert name == expected


def test_make_unique_name__fits_hostname() -> None:
    """Test that `make_unique_name` makes a name that fits in one DNS label."""

    domain = ".".join(["abcdefghij-abcdefghij-abcdefghij-abcdefghij"] * 5)

    name = make_unique_name(domain, datetime(2026, 12, 5, 12, 34, 56))

    assert len(name) == 63


def test_make_unique_name__is_unique_name() -> None:
    """Test that `make_unique_name` makes a name that `is_unique_name` recognises."""

    name = make_unique_name("cariad.engineering", datetime(2026, 12, 5, 12, 34, 56))

    assert is_unique_name(name, ("cariad.engineering",)) is True


@mark.parametrize(
    ("domain", "other"),
    [
        param("mysite.com", "my.site.com", id="dot"),
        param("my-site.com", "mysite.com", id="hyphen"),
        param("my-site.com", "my.site.com", id="hyphen and dot"),
        param(
            "a-b-c-d-e-f-g-h-i-j-k-l-m-n-o.example.com",
            "a-b-c-d-e-f-g-h-i-j-k-l-m-n-o.example.org",
            id="long domains",
        ),
        param(
            "abcdefghij.abcdefghij.abcdefghij.abcdefghij.abcde",
            "abcdefghij.abcdefghij.abcdefghij.abcdef.0af73ca1",
            id="shortened and hash-ended domains",
        ),
    ],
)
def test_make_unique_name__similar_domains(domain: str, other: str) -> None:
    """Test that `make_unique_name` makes a name unlike a similar domain's."""

    name = make_unique_name(domain, datetime(2026, 12, 5, 12, 34, 56))

    assert is_unique_name(name, (other,)) is False
