from pytest import mark, param

from hutch.unique_names import is_unique_name


@mark.parametrize(
    ("name", "domains"),
    [
        param(
            "cariad-engineering-20261205123456",
            ("cariad.engineering",),
            id="domain",
        ),
        param(
            "cariad-engineering-20261205123456",
            ("www.cariad.engineering", "cariad.engineering"),
            id="first of several domains",
        ),
        param(
            "cariad--engineering-dev-20261205123456",
            ("cariad-engineering.dev",),
            id="hyphenated domain",
        ),
        param(
            "abcdefghij-abcdefghij-abcdefghij-abcdef-0af73ca1-20261205123456",
            ("abcdefghij.abcdefghij.abcdefghij.abcdefghij.abcde",),
            id="long domain",
        ),
        param(
            "www-cariad-engineering-20261205123456",
            ("www.cariad.engineering", "cariad.engineering"),
            id="second of several domains",
        ),
        param(
            "cariad-engineering-20261205123456",
            ("Cariad.Engineering.",),
            id="unnormalised domain",
        ),
    ],
)
def test_is_unique_name(domains: tuple[str, ...], name: str) -> None:
    """Test that `is_unique_name` recognises a name made for any of the domains."""

    assert is_unique_name(name, domains) is True


@mark.parametrize(
    ("name", "domains"),
    [
        param(
            "cariad.engineering-20261205123456",
            ("cariad.engineering",),
            id="dotted stem",
        ),
        param(
            "cariadengineering-20261205123456",
            ("cariad.engineering",),
            id="dots removed",
        ),
        param(
            "cariad-engineering-dev-20261205123456",
            ("cariad-engineering.dev",),
            id="hyphen for a dot",
        ),
        param(
            "abcdefghij-abcdefghij-abcdefghij-abcdefghij-abcde-20261205123456",
            ("abcdefghij.abcdefghij.abcdefghij.abcdefghij.abcde",),
            id="long domain unshortened",
        ),
        param(
            "cariad-engineering-20261205123456",
            (),
            id="no domains",
        ),
        param(
            "cariad-engineering20261205123456",
            ("cariad.engineering",),
            id="no hyphen",
        ),
        param(
            None,
            ("cariad.engineering",),
            id="no name",
        ),
        param(
            "cariad-engineering",
            ("cariad.engineering",),
            id="no timestamp",
        ),
        param(
            "cariad-engineering-2026120512345a",
            ("cariad.engineering",),
            id="not all digits",
        ),
        param(
            "cariadXengineering-dev-20261205123456",
            ("cariad-engineering.dev",),
            id="other character for hyphen",
        ),
        param(
            "cariad-engineering-20261205123456",
            ("www.cariad.engineering", "blog.cariad.engineering"),
            id="other domains",
        ),
        param(
            "my-cariad-engineering-20261205123456",
            ("cariad.engineering",),
            id="prefix",
        ),
        param(
            "cariad-engineering-20261205123456-old",
            ("cariad.engineering",),
            id="suffix",
        ),
        param(
            "cariad-engineering-2026120512345",
            ("cariad.engineering",),
            id="too few digits",
        ),
        param(
            "cariad-engineering-202612051234567",
            ("cariad.engineering",),
            id="too many digits",
        ),
        param(
            "Cariad-Engineering-20261205123456",
            ("cariad.engineering",),
            id="uppercase name",
        ),
    ],
)
def test_is_unique_name__not(domains: tuple[str, ...], name: str | None) -> None:
    """Test that `is_unique_name` rejects a name that wasn't made for the domains."""

    assert is_unique_name(name, domains) is False
