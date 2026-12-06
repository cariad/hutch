from hutch.bunny import Bunny
from hutch.change import Change
from hutch.hostnames import find_hostname
from hutch.models import PullZone
from hutch.printing import COLOR
from hutch.step import step
from hutch.website import Website


def ensure_hostnames(
    bunny: Bunny,
    website: Website,
    pull_zone: PullZone,
    *,
    deploy: bool,
) -> None:
    """
    Make sure a pull zone serves both of a website's domains over HTTPS.

    Both domains become hostnames of the pull zone, with certificates. Only the
    website's own domain redirects HTTP requests to HTTPS itself. The redirecting
    domain leaves that to its redirect, so a website whose domains have swapped
    ends up the same as a new one.

    Args:
        bunny: bunny.net API client.
        website: Website.
        pull_zone: The website's pull zone.
        deploy: Whether to make changes. They're only previewed otherwise.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    for hostname in website.hostnames:
        color_hostname = COLOR["domain"](hostname)
        existing = find_hostname(pull_zone, hostname)

        with step(
            f"Adding {color_hostname} to pull zone...",
            deploy=deploy,
        ) as adding:
            if existing is None and adding.should(Change.CREATE):
                bunny.add_pull_zone_hostname(pull_zone.Id, hostname)

        with step(
            f"Requesting certificate for {color_hostname}...",
            deploy=deploy,
        ) as requesting:
            has_certificate = existing is not None and existing.HasCertificate

            if not has_certificate and requesting.should(Change.CREATE):
                bunny.load_free_certificate(hostname)

    domain = find_hostname(pull_zone, website.domain)
    redirecting_domain = find_hostname(pull_zone, website.redirecting_domain)

    with step(
        f"Enforcing HTTPS on {COLOR['domain'](website.domain)}...",
        deploy=deploy,
    ) as enforcing:
        enforced = domain is not None and domain.ForceSSL

        if not enforced and enforcing.should(Change.UPDATE):
            bunny.set_force_ssl(
                pull_zone.Id,
                website.domain,
                force_ssl=True,
            )

    with step(
        f"Letting {COLOR['domain'](website.redirecting_domain)}'s redirect "
        "handle HTTP...",
        deploy=deploy,
    ) as letting:
        enforced = redirecting_domain is not None and redirecting_domain.ForceSSL

        if enforced and letting.should(Change.UPDATE):
            bunny.set_force_ssl(
                pull_zone.Id,
                website.redirecting_domain,
                force_ssl=False,
            )
