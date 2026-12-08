from argparse import ArgumentTypeError

from pytest import mark, raises

from hutch.cli import parse_domain


@mark.parametrize(
    "domain",
    [
        "",
        ".",
        ".cariad.engineering",
        "blog..cariad.engineering",
    ],
)
def test_parse_domain__empty_label(domain: str) -> None:
    """Test that `parse_domain` rejects a domain name with an empty label."""

    with raises(ArgumentTypeError, match="isn't a domain name"):
        parse_domain(domain)


@mark.parametrize(
    "domain",
    [
        "blog.cariad.engineering",
        "cariad.engineering",
        "Cariad.Engineering.",
    ],
)
def test_parse_domain__valid(domain: str) -> None:
    """Test that `parse_domain` gives a valid domain name back as given."""

    parsed = parse_domain(domain)

    assert parsed == domain
