from dataclasses import dataclass


@dataclass(frozen=True)
class Website:
    """A website to deploy, and where its DNS records live."""

    dns_zone_domain: str
    """Domain of the DNS zone that holds the website's records."""

    dns_zone_id: int
    """ID of the DNS zone that holds the website's records."""

    domain: str
    """Normalised domain that the website is served at."""

    redirecting_domain: str
    """Normalised domain that redirects to the website's domain."""

    @property
    def hostnames(self) -> tuple[str, str]:
        """The website's domain, then the domain that redirects to it."""

        return (self.domain, self.redirecting_domain)
