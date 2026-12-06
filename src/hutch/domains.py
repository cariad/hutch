from dns.resolver import NXDOMAIN, NoAnswer, resolve


def get_nameservers(domain: str) -> tuple[str, ...]:
    """
    Look up a domain's nameservers in DNS.

    Args:
        domain: Domain name.

    Returns:
        Nameservers — normalised and sorted by `sort_domains`. Empty if the
        domain doesn't exist or has no nameservers.

    Raises:
        DNSException: The lookup failed.
    """

    try:
        answers = resolve(domain, "NS")

    except NXDOMAIN, NoAnswer:
        return ()

    return sort_domains(*[str(answer.target) for answer in answers])


def normalize_domain(domain: str) -> str:
    """
    Get a key for comparing domain names.

    Two names that differ only by letter case or trailing dots give equal keys.

    Args:
        domain: Domain name.

    Returns:
        Comparison key.
    """

    return domain.rstrip(".").lower()


def sort_domains(*domains: str | None) -> tuple[str, ...]:
    """
    Normalise, deduplicate and sort domain names, so that equal sets compare equal.

    Args:
        domains: Domain names. Empty names and `None` are dropped.

    Returns:
        Unique normalised domain names in alphabetical order.
    """

    return tuple(sorted({normalize_domain(domain) for domain in domains if domain}))


def get_possible_dns_zones(domain: str) -> tuple[str, ...]:
    """
    Get the domains whose DNS zones could hold a domain's records.

    Args:
        domain: Domain name.

    Returns:
        The normalised domain and each domain above it, closest first. The
        top-level domain is left out, because it can't be a DNS zone in
        bunny.net.
    """

    labels = normalize_domain(domain).split(".")
    return tuple(".".join(labels[index:]) for index in range(len(labels) - 1))


def get_record_name(domain: str, dns_zone: str) -> str:
    """
    Get a domain's record name, relative to the DNS zone that holds it.

    Args:
        domain: Domain name.
        dns_zone: Domain of the DNS zone.

    Returns:
        Record name, or an empty string for the DNS zone's own domain.

    Raises:
        ValueError: The domain isn't in the DNS zone.
    """

    domain = normalize_domain(domain)
    dns_zone = normalize_domain(dns_zone)

    if domain == dns_zone:
        return ""

    suffix = f".{dns_zone}"

    if not domain.endswith(suffix):
        raise ValueError(f"{domain} isn't in the DNS zone {dns_zone}")

    return domain.removesuffix(suffix)


def get_redirecting_domain(domain: str, dns_zone: str) -> str:
    """
    Get the domain that redirects to a website's domain.

    If the website's record name in its DNS zone starts with `www`, the
    redirecting domain is the website's domain without it. Otherwise, it's the
    website's domain with `www.` added.

    Args:
        domain: Domain of the website.
        dns_zone: Domain of the DNS zone that holds the website's records.

    Returns:
        Normalised redirecting domain.

    Raises:
        ValueError: The domain isn't in the DNS zone.
    """

    domain = normalize_domain(domain)
    first_label = get_record_name(domain, dns_zone).partition(".")[0]

    if first_label == "www":
        return domain.removeprefix("www.")

    return f"www.{domain}"
