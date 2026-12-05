from pytest import mark

from hutch.domains import normalize_domain, sort_domains


@mark.parametrize(
    ("a", "b"),
    [
        ("cariad.engineering", "Cariad.Engineering"),
        ("cariad.engineering", "CARIAD.ENGINEERING"),
        ("cariad.engineering", "cariad.engineering."),
        ("cariad.engineering", "Cariad.Engineering."),
    ],
)
def test_normalize_domain__equal(a: str, b: str) -> None:
    """Test that `normalize_domain` gives equal keys for the same domain."""

    assert normalize_domain(a) == normalize_domain(b)


@mark.parametrize(
    ("a", "b"),
    [
        ("cariad.engineering", "notcariad.engineering"),
        ("cariad.engineering", "www.cariad.engineering"),
        # Under IDNA2008, "ß" is its own letter rather than a spelling of "ss".
        ("faß.de", "fass.de"),
    ],
)
def test_normalize_domain__not_equal(a: str, b: str) -> None:
    """Test that `normalize_domain` gives different keys for different domains."""

    assert normalize_domain(a) != normalize_domain(b)


def test_sort_domains() -> None:
    """Test that `sort_domains` normalises and sorts domains."""

    domains = sort_domains(
        "delta.bunny.net.",
        "alpha.bunny.net.",
        None,
        "charlie.bunny.net",
        "ALPHA.BUNNY.NET",
        "",
        "bravo.bunny.net",
    )

    assert domains == (
        "alpha.bunny.net",
        "bravo.bunny.net",
        "charlie.bunny.net",
        "delta.bunny.net",
    )
