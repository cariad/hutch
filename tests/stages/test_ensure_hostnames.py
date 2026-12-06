from unittest.mock import Mock, call

from ansiscape import bright_green, yellow
from pytest import CaptureFixture, mark, param

from hutch.models import PullZone
from hutch.stages import ensure_hostnames
from hutch.website import Website
from tests.models import make_hostname


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_ensure_hostnames(
    capsys: CaptureFixture[str],
    deploy: bool,
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_hostnames` changes nothing when the pull zone serves both domains."""

    ensure_hostnames(
        mock_bunny,
        website,
        pull_zone,
        deploy=deploy,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    expected = (
        f"Adding {domain} to pull zone... {ok}\n"
        f"Requesting certificate for {domain}... {ok}\n"
        f"Adding {redirecting_domain} to pull zone... {ok}\n"
        f"Requesting certificate for {redirecting_domain}... {ok}\n"
        f"Enforcing HTTPS on {domain}... {ok}\n"
        f"Letting {redirecting_domain}'s redirect handle HTTP... {ok}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_hostnames__deploy_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_hostnames` adds both domains to a new pull zone, with certificates."""

    ensure_hostnames(
        mock_bunny,
        website,
        new_pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    created = bright_green("CREATED")
    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=True),
    ]

    expected_err = (
        f"Adding {domain} to pull zone... {created}\n"
        f"Requesting certificate for {domain}... {created}\n"
        f"Adding {redirecting_domain} to pull zone... {created}\n"
        f"Requesting certificate for {redirecting_domain}... {created}\n"
        f"Enforcing HTTPS on {domain}... {bright_green('UPDATED')}\n"
        f"Letting {redirecting_domain}'s redirect handle HTTP... "
        f"{bright_green('OK')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_hostnames__deploy_no_certificates(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_hostnames` requests certificates for hostnames that have none."""

    unfinished = pull_zone.model_copy(
        update={
            "Hostnames": [
                make_hostname(20, "cariad.engineering", force_ssl=True),
                make_hostname(30, "www.cariad.engineering"),
            ],
        },
    )

    ensure_hostnames(
        mock_bunny,
        website,
        unfinished,
        deploy=True,
    )

    captured = capsys.readouterr()

    created = bright_green("CREATED")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.load_free_certificate("cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
    ]

    expected_err = (
        f"Adding {domain} to pull zone... {ok}\n"
        f"Requesting certificate for {domain}... {created}\n"
        f"Adding {redirecting_domain} to pull zone... {ok}\n"
        f"Requesting certificate for {redirecting_domain}... {created}\n"
        f"Enforcing HTTPS on {domain}... {ok}\n"
        f"Letting {redirecting_domain}'s redirect handle HTTP... {ok}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_hostnames__deploy_redirecting_domain_missing(
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_hostnames` adds only the domain that the pull zone is missing."""

    unfinished = pull_zone.model_copy(
        update={
            "Hostnames": [
                make_hostname(
                    20,
                    "Cariad.Engineering",
                    force_ssl=True,
                    has_certificate=True,
                ),
            ],
        },
    )

    ensure_hostnames(
        mock_bunny,
        website,
        unfinished,
        deploy=True,
    )

    expected = [
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
    ]

    assert mock_bunny.method_calls == expected


def test_ensure_hostnames__deploy_www(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website_www: Website,
) -> None:
    """Test that `ensure_hostnames` swaps which domain enforces HTTPS when the domains have swapped."""

    ensure_hostnames(
        mock_bunny,
        website_www,
        pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    domain = yellow("www.cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("cariad.engineering")
    updated = bright_green("UPDATED")

    expected_calls = [
        call.set_force_ssl(456, "www.cariad.engineering", force_ssl=True),
        call.set_force_ssl(456, "cariad.engineering", force_ssl=False),
    ]

    expected_err = (
        f"Adding {domain} to pull zone... {ok}\n"
        f"Requesting certificate for {domain}... {ok}\n"
        f"Adding {redirecting_domain} to pull zone... {ok}\n"
        f"Requesting certificate for {redirecting_domain}... {ok}\n"
        f"Enforcing HTTPS on {domain}... {updated}\n"
        f"Letting {redirecting_domain}'s redirect handle HTTP... {updated}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_hostnames__preview_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_hostnames` previews adding both domains without adding them."""

    ensure_hostnames(
        mock_bunny,
        website,
        new_pull_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")
    would_create = yellow("WOULD CREATE")

    expected = (
        f"Adding {domain} to pull zone... {would_create}\n"
        f"Requesting certificate for {domain}... {would_create}\n"
        f"Adding {redirecting_domain} to pull zone... {would_create}\n"
        f"Requesting certificate for {redirecting_domain}... {would_create}\n"
        f"Enforcing HTTPS on {domain}... {yellow('WOULD UPDATE')}\n"
        f"Letting {redirecting_domain}'s redirect handle HTTP... "
        f"{bright_green('OK')}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_hostnames__preview_no_hostnames(
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_hostnames` previews a pull zone that lists no hostnames without changing it."""

    ensure_hostnames(
        mock_bunny,
        website,
        pull_zone.model_copy(update={"Hostnames": None}),
        deploy=False,
    )

    assert mock_bunny.method_calls == []


def test_ensure_hostnames__preview_www(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website_www: Website,
) -> None:
    """Test that `ensure_hostnames` previews swapping which domain enforces HTTPS without swapping."""

    ensure_hostnames(
        mock_bunny,
        website_www,
        pull_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    domain = yellow("www.cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("cariad.engineering")
    would_update = yellow("WOULD UPDATE")

    expected = (
        f"Adding {domain} to pull zone... {ok}\n"
        f"Requesting certificate for {domain}... {ok}\n"
        f"Adding {redirecting_domain} to pull zone... {ok}\n"
        f"Requesting certificate for {redirecting_domain}... {ok}\n"
        f"Enforcing HTTPS on {domain}... {would_update}\n"
        f"Letting {redirecting_domain}'s redirect handle HTTP... {would_update}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []
