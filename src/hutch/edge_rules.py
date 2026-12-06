from collections.abc import Hashable, Sequence
from dataclasses import dataclass

from hutch.configuration import Configuration
from hutch.domains import normalize_domain
from hutch.models import AddPullZoneEdgeRule, PullZoneEdgeRule, PullZoneEdgeRuleTrigger

ONE_YEAR = 31_536_000
"""One year (365 days), in seconds."""

REDIRECT = 1
"""bunny.net's edge rule action type for redirecting a request."""


@dataclass(frozen=True)
class EdgeRuleMatch:
    """How a pull zone's edge rules compare with the ones Hutch wants."""

    missing: tuple[AddPullZoneEdgeRule, ...]
    """Edge rules Hutch wants that the pull zone doesn't have."""

    unwanted: tuple[PullZoneEdgeRule, ...]
    """Edge rules the pull zone has that Hutch doesn't want."""


def _make_extension_trigger(extension: str) -> PullZoneEdgeRuleTrigger:
    """
    Make an edge rule trigger that matches files with a filename extension.

    Args:
        extension: Filename extension, without a leading dot.

    Returns:
        Trigger.
    """

    return PullZoneEdgeRuleTrigger(
        PatternMatches=[extension],
        PatternMatchingType=0,  # Any
        Type=3,  # URL Extension
    )


def _make_successful_extension_triggers(
    extension: str,
) -> list[PullZoneEdgeRuleTrigger]:
    """
    Make edge rule triggers that match successful responses for an extension.

    The triggers match files with the filename extension. A response is
    successful when its status code is 200 (OK), 206 (Partial Content), or 304
    (Not Modified).

    Args:
        extension: Filename extension, without a leading dot.

    Returns:
        Triggers, for an edge rule that needs all of them to match.
    """

    return [
        _make_extension_trigger(extension),
        PullZoneEdgeRuleTrigger(
            PatternMatches=["200", "206", "304"],
            PatternMatchingType=0,  # Any
            Type=8,  # Status Code
        ),
    ]


def count_edge_rules(configuration: Configuration) -> int:
    """
    Count the edge rules that Hutch gives a website's pull zone.

    That's two redirects, one edge rule for each content type, and two for each
    extension of immutable files.

    Args:
        configuration: Hutch's configuration.

    Returns:
        Number of edge rules.
    """

    redirects = 2
    content_types = len(configuration.get_content_types())
    immutable = 2 * len(configuration.get_immutable())

    return redirects + content_types + immutable


def get_edge_rule_key(edge_rule: AddPullZoneEdgeRule) -> Hashable:
    """
    Get a key for comparing edge rules.

    Two edge rules that do the same thing give equal keys, whatever order their
    triggers and patterns are in. Only what Hutch sets on an edge rule is
    compared.

    Args:
        edge_rule: Edge rule.

    Returns:
        Comparison key.
    """

    triggers = sorted(
        (
            tuple(sorted(trigger.PatternMatches or [])),
            trigger.PatternMatchingType,
            trigger.Type,
        )
        for trigger in edge_rule.Triggers or []
    )

    return (
        edge_rule.ActionParameter1 or "",
        edge_rule.ActionParameter2 or "",
        edge_rule.ActionType,
        edge_rule.Description or "",
        edge_rule.Enabled,
        edge_rule.TriggerMatchingType,
        tuple(triggers),
    )


def make_content_type_edge_rule(
    extension: str,
    content_type: str,
) -> AddPullZoneEdgeRule:
    """
    Make an edge rule that sets the content type of files with a filename extension.

    "Not found" responses keep their own content type, so a missing file's 404
    page is still served as a page.

    Args:
        extension: Filename extension, without a leading dot.
        content_type: Content type to serve the files with.

    Returns:
        Edge rule.
    """

    return AddPullZoneEdgeRule(
        ActionParameter1="Content-Type",
        ActionParameter2=content_type,
        ActionType=5,  # Set Response Header
        Description=f"Serve .{extension} files as {content_type}",
        Enabled=True,
        TriggerMatchingType=1,  # All
        Triggers=[
            _make_extension_trigger(extension),
            PullZoneEdgeRuleTrigger(
                PatternMatches=["404"],
                PatternMatchingType=2,  # None
                Type=8,  # Status Code
            ),
        ],
    )


def make_immutable_edge_rules(
    extension: str,
) -> tuple[AddPullZoneEdgeRule, AddPullZoneEdgeRule]:
    """
    Make the edge rules that cache files with a filename extension for a year.

    The files are cached for a year both in the pull zone and in browsers, and
    browsers are told that the files never change. Only successful responses are
    cached for a year. Errors and "not found" responses keep the pull zone's own
    cache times, so a missing file can still be added later, and browsers don't
    keep a failure.

    Args:
        extension: Filename extension, without a leading dot.

    Returns:
        The edge rule that caches in the pull zone, and the one that caches in
        browsers.
    """

    return (
        AddPullZoneEdgeRule(
            ActionParameter1=str(ONE_YEAR),
            ActionParameter2=None,
            ActionType=3,  # Override Cache Time
            Description=f"Cache .{extension} files for a year in the pull zone",
            Enabled=True,
            TriggerMatchingType=1,  # All
            Triggers=_make_successful_extension_triggers(extension),
        ),
        AddPullZoneEdgeRule(
            ActionParameter1="Cache-Control",
            ActionParameter2=f"public, max-age={ONE_YEAR}, immutable",
            ActionType=5,  # Set Response Header
            Description=f"Cache .{extension} files for a year in browsers",
            Enabled=True,
            TriggerMatchingType=1,  # All
            Triggers=_make_successful_extension_triggers(extension),
        ),
    )


def make_redirect_edge_rule(
    hostname: str,
    destination: str,
    *,
    except_acme_challenges: bool = False,
) -> AddPullZoneEdgeRule:
    """
    Make an edge rule that permanently redirects a hostname's requests to another.

    The redirect is to HTTPS, and keeps the request's path and query string.

    Args:
        hostname: Hostname to redirect from.
        destination: Hostname to redirect to.
        except_acme_challenges: Don't redirect requests for ACME challenges, so
            bunny.net can still renew the hostname's certificate.

    Returns:
        Edge rule.
    """

    destination = normalize_domain(destination)
    hostname = normalize_domain(hostname)

    triggers = [
        PullZoneEdgeRuleTrigger(
            PatternMatches=[f"*://{hostname}/*"],
            PatternMatchingType=0,  # Any
            Type=0,  # URL
        ),
    ]

    if except_acme_challenges:
        triggers.append(
            PullZoneEdgeRuleTrigger(
                PatternMatches=[f"*://{hostname}/.well-known/acme-challenge/*"],
                PatternMatchingType=2,  # None
                Type=0,  # URL
            ),
        )

    return AddPullZoneEdgeRule(
        # bunny.net replaces {{path}} with the request's path and query string.
        ActionParameter1=f"https://{destination}" + "{{path}}",
        ActionParameter2="301",
        ActionType=REDIRECT,
        Description=f"Redirect {hostname} to {destination}",
        Enabled=True,
        TriggerMatchingType=1,  # All
        Triggers=triggers,
    )


def match_edge_rules(
    existing: Sequence[PullZoneEdgeRule],
    wanted: Sequence[AddPullZoneEdgeRule],
) -> EdgeRuleMatch:
    """
    Compare a pull zone's edge rules with the ones Hutch wants.

    Each edge rule Hutch wants is matched with one existing edge rule that does
    the same thing, so copies of it are unwanted. An existing edge rule that does
    anything more than Hutch's own never matches. Edge rules that bunny.net
    refuses to delete are never unwanted.

    Args:
        existing: The pull zone's edge rules.
        wanted: The edge rules Hutch wants.

    Returns:
        The edge rules that are missing, and the ones that are unwanted.
    """

    unmatched = list(existing)
    missing: list[AddPullZoneEdgeRule] = []

    for wanted_edge_rule in wanted:
        key = get_edge_rule_key(wanted_edge_rule)

        match = next(
            (
                edge_rule
                for edge_rule in unmatched
                if not edge_rule.ActionParameter3
                and not edge_rule.ExtraActions
                and get_edge_rule_key(edge_rule) == key
            ),
            None,
        )

        if match is None:
            missing.append(wanted_edge_rule)
        else:
            unmatched.remove(match)

    return EdgeRuleMatch(
        missing=tuple(missing),
        unwanted=tuple(edge_rule for edge_rule in unmatched if not edge_rule.ReadOnly),
    )


def pair_edge_rules(
    missing: Sequence[AddPullZoneEdgeRule],
    unwanted: Sequence[PullZoneEdgeRule],
) -> tuple[tuple[AddPullZoneEdgeRule, PullZoneEdgeRule], ...]:
    """
    Pair missing edge rules with unwanted ones to replace in place.

    Replacing an unwanted edge rule with a missing one, rather than adding the
    missing one, keeps the pull zone under bunny.net's limit on edge rules.

    A missing edge rule is paired with an unwanted one that has the same
    description first, since that's most likely an older version of it. Missing
    edge rules that are left are paired with unwanted ones that are left, in
    order. An edge rule that's left over on either side isn't paired.

    Args:
        missing: Edge rules Hutch wants that the pull zone doesn't have.
        unwanted: Edge rules the pull zone has that Hutch doesn't want.

    Returns:
        Each missing edge rule that's paired, with the unwanted edge rule it
        replaces.
    """

    pairs: list[tuple[AddPullZoneEdgeRule, PullZoneEdgeRule]] = []
    unpaired_missing: list[AddPullZoneEdgeRule] = []
    unpaired_unwanted = list(unwanted)

    for missing_edge_rule in missing:
        older = next(
            (
                edge_rule
                for edge_rule in unpaired_unwanted
                if edge_rule.Description == missing_edge_rule.Description
            ),
            None,
        )

        if older is None:
            unpaired_missing.append(missing_edge_rule)
        else:
            unpaired_unwanted.remove(older)
            pairs.append((missing_edge_rule, older))

    pairs.extend(zip(unpaired_missing, unpaired_unwanted, strict=False))

    return tuple(pairs)
