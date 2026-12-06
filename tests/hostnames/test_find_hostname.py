from pytest import mark, param

from hutch.hostnames import find_hostname
from hutch.models import PullZone
from tests.models import make_hostname


@mark.parametrize(
    ("hostname", "expected_id"),
    [
        param("cariad.engineering", 20, id="custom hostname"),
        param("www.cariad.engineering", 30, id="other custom hostname"),
        param(
            "cariad-engineering-20261205123456.b-cdn.net",
            10,
            id="system hostname",
        ),
        param("Cariad.Engineering.", 20, id="unnormalised hostname"),
    ],
)
def test_find_hostname(
    expected_id: int,
    hostname: str,
    pull_zone: PullZone,
) -> None:
    """Test that `find_hostname` finds the pull zone's hostname."""

    found = find_hostname(pull_zone, hostname)

    assert found is not None
    assert found.Id == expected_id


@mark.parametrize(
    "hostname",
    [
        param("", id="empty"),
        param("blog.cariad.engineering", id="subdomain"),
        param("engineering", id="suffix"),
    ],
)
def test_find_hostname__missing(
    hostname: str,
    pull_zone: PullZone,
) -> None:
    """Test that `find_hostname` finds nothing when the pull zone lacks the hostname."""

    found = find_hostname(pull_zone, hostname)

    assert found is None


def test_find_hostname__no_hostnames(pull_zone: PullZone) -> None:
    """Test that `find_hostname` finds nothing when the pull zone has no hostnames."""

    pull_zone = pull_zone.model_copy(
        update={
            "Hostnames": None,
        },
    )

    found = find_hostname(pull_zone, "cariad.engineering")

    assert found is None


def test_find_hostname__no_value(pull_zone: PullZone) -> None:
    """Test that `find_hostname` skips a hostname that has no value."""

    expected = make_hostname(40, "cariad.engineering")

    pull_zone = pull_zone.model_copy(
        update={
            "Hostnames": [
                make_hostname(20, None),
                make_hostname(30, ""),
                expected,
            ],
        },
    )

    found = find_hostname(pull_zone, "cariad.engineering")

    assert found is expected


def test_find_hostname__unnormalised_value(pull_zone: PullZone) -> None:
    """Test that `find_hostname` finds a hostname in any letter case."""

    expected = make_hostname(20, "Cariad.Engineering")

    pull_zone = pull_zone.model_copy(
        update={
            "Hostnames": [expected],
        },
    )

    found = find_hostname(pull_zone, "cariad.engineering")

    assert found is expected
