from functools import partial

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.hostnames import find_hostname
from hutch.models import PullZone
from hutch.planned_change import PlannedChange
from hutch.resources import Resources
from hutch.website import Website


def _add_hostname(
    bunny: Bunny,
    resources: Resources,
    *,
    hostname: str,
) -> None:
    """
    Add a hostname to a website's pull zone.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
        hostname: Hostname.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.add_pull_zone_hostname(resources.get_pull_zone().Id, hostname)


def _request_certificate(
    bunny: Bunny,
    resources: Resources,
    *,
    enforce_https: bool,
    hostname: str,
) -> None:
    """
    Request a certificate for a hostname of a website's pull zone.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
        enforce_https: Whether to have the hostname redirect HTTP requests to
            HTTPS once it has its certificate.
        hostname: Hostname.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.load_free_certificate(hostname)

    if enforce_https:
        _set_force_ssl(bunny, resources, force_ssl=True, hostname=hostname)


def _set_force_ssl(
    bunny: Bunny,
    resources: Resources,
    *,
    force_ssl: bool,
    hostname: str,
) -> None:
    """
    Set whether a hostname of a website's pull zone redirects HTTP requests to HTTPS.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
        force_ssl: Whether the hostname redirects HTTP requests to HTTPS.
        hostname: Hostname.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.set_force_ssl(
        resources.get_pull_zone().Id,
        hostname,
        force_ssl=force_ssl,
    )


def plan_hostnames(
    website: Website,
    pull_zone: PullZone | None,
) -> list[PlannedChange]:
    """
    Plan the changes that have a pull zone serve a website's domains over HTTPS.

    Both domains become hostnames of the pull zone, with certificates. Only the
    website's own domain redirects HTTP requests to HTTPS itself. The redirecting domain
    leaves that to its redirect, so a website whose domains have swapped ends up the
    same as a new one.

    A hostname that's new to the pull zone has HTTPS enforced as part of requesting its
    certificate. Enforcing HTTPS is a change of its own only for a hostname the pull
    zone already has.

    Args:
        website: Website.
        pull_zone: The website's pull zone, if it has one.

    Returns:
        Planned changes, in the order to make them.
    """

    changes: list[PlannedChange] = []

    for hostname in website.hostnames:
        existing = find_hostname(pull_zone, hostname) if pull_zone else None

        if existing is None:
            changes.append(
                PlannedChange(
                    apply=partial(_add_hostname, hostname=hostname),
                    kind=Change.CREATE,
                    text=t"Add {hostname:domain} to the pull zone",
                ),
            )

        if existing is None or not existing.HasCertificate:
            changes.append(
                PlannedChange(
                    apply=partial(
                        _request_certificate,
                        enforce_https=existing is None and hostname == website.domain,
                        hostname=hostname,
                    ),
                    kind=Change.CREATE,
                    text=t"Request a certificate for {hostname:domain}",
                ),
            )

    domain = website.domain
    redirecting_domain = website.redirecting_domain

    existing_domain = find_hostname(pull_zone, domain) if pull_zone else None

    existing_redirecting_domain = (
        find_hostname(pull_zone, redirecting_domain) if pull_zone else None
    )

    if existing_domain is not None and not existing_domain.ForceSSL:
        changes.append(
            PlannedChange(
                apply=partial(_set_force_ssl, force_ssl=True, hostname=domain),
                kind=Change.UPDATE,
                text=t"Enforce HTTPS on {domain:domain}",
            ),
        )

    if existing_redirecting_domain is not None and existing_redirecting_domain.ForceSSL:
        changes.append(
            PlannedChange(
                apply=partial(
                    _set_force_ssl,
                    force_ssl=False,
                    hostname=redirecting_domain,
                ),
                kind=Change.UPDATE,
                text=t"Let {redirecting_domain:domain}'s redirect handle HTTP",
            ),
        )

    return changes
