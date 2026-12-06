from typing import Any

from hutch.models import (
    AddPullZoneEdgeRule,
    DnsRecord,
    PullZoneEdgeRule,
    PullZoneHostname,
)


def make_dns_record(
    dns_record_id: int,
    name: str | None,
    value: str | None,
    *,
    accelerated: bool = False,
    disabled: bool = False,
    record_type: int = 2,
) -> DnsRecord:
    """
    Make a DNS record that a DNS zone already has.

    Args:
        dns_record_id: DNS record ID.
        name: Record name, relative to the DNS zone's domain.
        value: Record value.
        accelerated: Whether bunny.net's CDN serves the record's traffic.
        disabled: Whether bunny.net leaves the record out of its answers.
        record_type: bunny.net's record type. A CNAME record if omitted.

    Returns:
        DNS record.
    """

    return DnsRecord(
        Accelerated=accelerated,
        Disabled=disabled,
        Id=dns_record_id,
        Name=name,
        Type=record_type,
        Value=value,
    )


def make_edge_rule(
    edge_rule: AddPullZoneEdgeRule,
    guid: str,
    *,
    action_parameter_3: str | None = None,
    extra_actions: list[dict[str, Any]] | None = None,
    read_only: bool = False,
) -> PullZoneEdgeRule:
    """
    Make an edge rule that a pull zone already has.

    Args:
        edge_rule: The edge rule as it was added.
        guid: Edge rule ID.
        action_parameter_3: Third action parameter.
        extra_actions: Actions to take as well as the main one.
        read_only: Whether bunny.net refuses to change or delete the edge rule.

    Returns:
        Edge rule.
    """

    return PullZoneEdgeRule(
        **edge_rule.model_dump(),
        ActionParameter3=action_parameter_3,
        ExtraActions=extra_actions,
        Guid=guid,
        ReadOnly=read_only,
    )


def make_hostname(
    hostname_id: int,
    value: str | None,
    *,
    force_ssl: bool = False,
    has_certificate: bool = False,
    is_system_hostname: bool = False,
) -> PullZoneHostname:
    """
    Make a hostname that a pull zone already has.

    Args:
        hostname_id: Hostname ID.
        value: Hostname.
        force_ssl: Whether the hostname redirects HTTP requests to HTTPS.
        has_certificate: Whether the hostname has a certificate.
        is_system_hostname: Whether bunny.net made the hostname.

    Returns:
        Hostname.
    """

    return PullZoneHostname(
        ForceSSL=force_ssl,
        HasCertificate=has_certificate,
        Id=hostname_id,
        IsSystemHostname=is_system_hostname,
        Value=value,
    )
