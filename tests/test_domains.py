from unittest.mock import Mock

from dns.exception import DNSException, Timeout
from dns.name import from_text
from dns.resolver import NXDOMAIN, NoAnswer
from pytest import MonkeyPatch, fixture, mark, raises

from hutch.domains import get_nameservers, normalize_domain, sort_domains


@fixture
def mock_resolve(monkeypatch: MonkeyPatch) -> Mock:
    """A mock DNS resolver for `hutch.domains` to give canned answers to."""

    mock = Mock()
    monkeypatch.setattr("hutch.domains.resolve", mock)

    return mock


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
