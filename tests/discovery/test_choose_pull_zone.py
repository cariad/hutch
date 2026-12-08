from pytest import mark, param, raises

from hutch.discovery import choose_pull_zone
from hutch.exceptions import ProblemFound
from hutch.models import PullZone
from hutch.problem_slug import ProblemSlug
from hutch.website import Website
from tests.models import make_hostname


def test_choose_pull_zone(
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` chooses the pull zone with the website's domain."""

    other = new_pull_zone.model_copy(
        update={
            "Hostnames": [make_hostname(40, "example.com")],
            "Id": 789,
            "Name": "example",
        },
    )

    serving = new_pull_zone.model_copy(
        update={
            "Hostnames": [make_hostname(20, "cariad.engineering")],
            "Name": "website",
        },
    )

    chosen = choose_pull_zone([other, serving], website)

    assert chosen is serving


def test_choose_pull_zone__custom_hostname_not_adopted(
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` won't adopt a pull zone with a custom hostname."""

    # Its unique name alone would make it look like an unfinished deployment.
    finished = new_pull_zone.model_copy(
        update={
            "Hostnames": [
                make_hostname(
                    10,
                    "cariad-engineering-20261205123456.b-cdn.net",
                    is_system_hostname=True,
                ),
                make_hostname(40, "example.com"),
            ],
        },
    )

    chosen = choose_pull_zone([finished], website)

    assert chosen is None


def test_choose_pull_zone__different_pull_zones(
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` raises when the domains have separate pull zones."""

    apex = new_pull_zone.model_copy(
        update={
            "Hostnames": [make_hostname(20, "cariad.engineering")],
        },
    )

    www = new_pull_zone.model_copy(
        update={
            "Hostnames": [make_hostname(30, "www.cariad.engineering")],
            "Id": 789,
        },
    )

    with raises(ProblemFound) as ex:
        choose_pull_zone([apex, www], website)

    assert ex.value.problem.slug is ProblemSlug.DOMAINS_IN_DIFFERENT_PULL_ZONES


def test_choose_pull_zone__letter_case(
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` ignores the letter case of hostnames."""

    serving = new_pull_zone.model_copy(
        update={
            "Hostnames": [make_hostname(20, "Cariad.Engineering")],
            "Name": "website",
        },
    )

    chosen = choose_pull_zone([serving], website)

    assert chosen is serving


def test_choose_pull_zone__newest(
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` chooses the newest of several unfinished ones."""

    newest = new_pull_zone.model_copy(update={"Id": 789})
    oldest = new_pull_zone.model_copy(update={"Id": 400})

    chosen = choose_pull_zone([new_pull_zone, newest, oldest], website)

    assert chosen is newest


def test_choose_pull_zone__none(website: Website) -> None:
    """Test that `choose_pull_zone` chooses nothing when there are no pull zones."""

    chosen = choose_pull_zone([], website)

    assert chosen is None


def test_choose_pull_zone__redirecting_domain(
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` chooses a pull zone with the redirecting domain."""

    serving = new_pull_zone.model_copy(
        update={
            "Hostnames": [make_hostname(30, "www.cariad.engineering")],
            "Name": "website",
        },
    )

    chosen = choose_pull_zone([serving], website)

    assert chosen is serving


@mark.parametrize(
    "name",
    [
        param("blog-cariad-engineering-20261205123456", id="subdomain"),
        param("cariad-engineering", id="no timestamp"),
        param("cariad-engineering-2026120512345", id="short timestamp"),
        param("cariad-engineering-20261205123456-copy", id="suffix"),
        param("cariad-engineering-blog-20261205123456", id="longer domain"),
        param(None, id="no name"),
    ],
)
def test_choose_pull_zone__similar_name_not_adopted(
    name: str | None,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` leaves pull zones named for other websites."""

    other = new_pull_zone.model_copy(update={"Name": name})

    chosen = choose_pull_zone([other], website)

    assert chosen is None


@mark.parametrize(
    "name",
    [
        param("cariad-engineering-20261205123456", id="domain"),
        param("www-cariad-engineering-20261205123456", id="redirecting domain"),
    ],
)
def test_choose_pull_zone__unfinished(
    name: str,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `choose_pull_zone` adopts an unfinished pull zone for either domain."""

    unfinished = new_pull_zone.model_copy(update={"Name": name})

    chosen = choose_pull_zone([unfinished], website)

    assert chosen is unfinished
