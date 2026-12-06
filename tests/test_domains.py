from unittest.mock import Mock

from dns.exception import DNSException, Timeout
from dns.name import from_text
from dns.resolver import NXDOMAIN, NoAnswer
from pytest import mark, raises

from hutch.domains import (
    get_nameservers,
    get_possible_dns_zones,
    get_record_name,
    get_redirecting_domain,
    normalize_domain,
    sort_domains,
)


def test_get_nameservers(mock_resolve: Mock) -> None:
    """Test that `get_nameservers` gives a domain's sorted, normalised nameservers."""

    mock_resolve.return_value = [
        Mock(target=from_text("KIKI.bunny.net")),
        Mock(target=from_text("coco.bunny.net")),
    ]

    nameservers = get_nameservers("cariad.engineering")

    assert nameservers == (
        "coco.bunny.net",
        "kiki.bunny.net",
    )

    mock_resolve.assert_called_once_with("cariad.engineering", "NS")


@mark.parametrize(
    "error",
    [
        NoAnswer,
        NXDOMAIN,
    ],
)
def test_get_nameservers__none(
    error: type[DNSException],
    mock_resolve: Mock,
) -> None:
    """Test that `get_nameservers` gives no nameservers when the domain has none."""

    mock_resolve.side_effect = error

    nameservers = get_nameservers("cariad.engineering")

    assert nameservers == ()


def test_get_nameservers__lookup_failed(mock_resolve: Mock) -> None:
    """Test that `get_nameservers` raises when the lookup fails."""

    mock_resolve.side_effect = Timeout

    with raises(Timeout):
        get_nameservers("cariad.engineering")


@mark.parametrize(
    ("domain", "expected"),
    [
        (
            "blog.cariad.engineering",
            (
                "blog.cariad.engineering",
                "cariad.engineering",
            ),
        ),
        (
            "Blog.Cariad.Engineering.",
            (
                "blog.cariad.engineering",
                "cariad.engineering",
            ),
        ),
        (
            "cariad.engineering",
            ("cariad.engineering",),
        ),
        ("engineering", ()),
        (
            "www.blog.cariad.engineering",
            (
                "www.blog.cariad.engineering",
                "blog.cariad.engineering",
                "cariad.engineering",
            ),
        ),
    ],
)
def test_get_possible_dns_zones(
    domain: str,
    expected: tuple[str, ...],
) -> None:
    """Test that `get_possible_dns_zones` returns closest first."""

    dns_zones = get_possible_dns_zones(domain)

    assert dns_zones == expected


@mark.parametrize(
    ("domain", "dns_zone", "expected"),
    [
        ("blog.cariad.engineering", "cariad.engineering", "blog"),
        ("blog.cariad.engineering", "Cariad.Engineering.", "blog"),
        ("Blog.Cariad.Engineering.", "cariad.engineering", "blog"),
        ("cariad.engineering", "cariad.engineering", ""),
        ("Cariad.Engineering.", "cariad.engineering", ""),
        ("www.blog.cariad.engineering", "cariad.engineering", "www.blog"),
        ("www.cariad.engineering", "cariad.engineering", "www"),
    ],
)
def test_get_record_name(domain: str, dns_zone: str, expected: str) -> None:
    """Test that `get_record_name` gives a domain's name relative to its DNS zone."""

    record_name = get_record_name(domain, dns_zone)

    assert record_name == expected


@mark.parametrize(
    ("domain", "dns_zone"),
    [
        ("cariad.engineering", "blog.cariad.engineering"),
        ("cariad.engineering", "example.com"),
        ("notcariad.engineering", "cariad.engineering"),
    ],
)
def test_get_record_name__not_in_dns_zone(domain: str, dns_zone: str) -> None:
    """Test that `get_record_name` raises when the domain isn't in the DNS zone."""

    with raises(ValueError, match="isn't in the DNS zone"):
        get_record_name(domain, dns_zone)


@mark.parametrize(
    ("domain", "dns_zone", "expected"),
    [
        (
            "blog.cariad.engineering",
            "blog.cariad.engineering",
            "www.blog.cariad.engineering",
        ),
        (
            "blog.cariad.engineering",
            "cariad.engineering",
            "www.blog.cariad.engineering",
        ),
        ("cariad.engineering", "cariad.engineering", "www.cariad.engineering"),
        (
            "www.blog.cariad.engineering",
            "cariad.engineering",
            "blog.cariad.engineering",
        ),
        ("www.cariad.engineering", "cariad.engineering", "cariad.engineering"),
        # The DNS zone's own domain gets a partner, even if it starts with "www".
        (
            "www.cariad.engineering",
            "www.cariad.engineering",
            "www.www.cariad.engineering",
        ),
        ("WWW.Cariad.Engineering.", "cariad.engineering", "cariad.engineering"),
        # Only a whole "www" label counts.
        (
            "wwwblog.cariad.engineering",
            "cariad.engineering",
            "www.wwwblog.cariad.engineering",
        ),
    ],
)
def test_get_redirecting_domain(domain: str, dns_zone: str, expected: str) -> None:
    """Test that `get_redirecting_domain` adds or removes a leading `www`."""

    redirecting_domain = get_redirecting_domain(domain, dns_zone)

    assert redirecting_domain == expected


def test_get_redirecting_domain__not_in_dns_zone() -> None:
    """Test that `get_redirecting_domain` raises when the domain isn't in the DNS zone."""

    with raises(ValueError, match="isn't in the DNS zone"):
        get_redirecting_domain("blog.example.com", "cariad.engineering")


@mark.parametrize(
    ("a", "b"),
    [
        ("cariad.engineering", "Cariad.Engineering"),
        ("cariad.engineering", "cariad.engineering."),
    ],
)
def test_normalize_domain__equal(a: str, b: str) -> None:
    """Test that `normalize_domain` gives equal keys for the same domain."""

    assert normalize_domain(a) == normalize_domain(b)


@mark.parametrize(
    ("a", "b"),
    [
        ("cariad.engineering", "notcariad.engineering"),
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
