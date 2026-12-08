from collections.abc import Sequence
from functools import partial
from string.templatelib import Template

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.configuration import Configuration
from hutch.edge_rules import (
    REDIRECT,
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
    match_edge_rules,
    pair_edge_rules,
)
from hutch.hostnames import get_system_hostname
from hutch.models import AddPullZoneEdgeRule, PullZone, PullZoneEdgeRule
from hutch.planned_change import PlannedChange
from hutch.resources import Resources
from hutch.website import Website

_UNKNOWN_SYSTEM_HOSTNAME = "unknown.b-cdn.net"
"""
Stands in for the system hostname of a pull zone that doesn't exist yet.

Edge rules are made with it only to plan with. They're made again, with the pull zone's
real system hostname, before they're added.
"""

type _Group = tuple[Template, Sequence[AddPullZoneEdgeRule]]
"""What some edge rules do together, to show the user, and the edge rules."""


def _delete_edge_rule(
    bunny: Bunny,
    resources: Resources,
    *,
    guid: str,
) -> None:
    """
    Delete an edge rule from a website's pull zone.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
        guid: ID of the edge rule.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    bunny.delete_edge_rule(resources.get_pull_zone().Id, guid)


def _do_nothing(bunny: Bunny, resources: Resources) -> None:
    """
    Make a change that an earlier change already made.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
    """

    # An unwanted edge rule that another edge rule replaced in place is already gone by
    # the time its own change is made.


def _is_older_version(
    existing: PullZoneEdgeRule,
    edge_rule: AddPullZoneEdgeRule,
) -> bool:
    """
    Check whether an existing edge rule is an older version of another.

    Args:
        existing: Existing edge rule.
        edge_rule: Edge rule Hutch wants.

    Returns:
        `True` if the edge rules have the same description, otherwise `False`.
    """

    return existing.Description == edge_rule.Description


def _make_groups(
    configuration: Configuration,
    website: Website,
    system_hostname: str,
) -> list[_Group]:
    """
    Make the edge rules Hutch wants a website's pull zone to have.

    The same configuration and website always give the same groups in the same order,
    with the same number of edge rules in each. Only the edge rule that redirects the
    system hostname depends on the system hostname.

    Args:
        configuration: Hutch's configuration.
        website: Website.
        system_hostname: The pull zone's `b-cdn.net` hostname.

    Returns:
        Edge rules, grouped by what they do together, in the order to add them.
    """

    # `Configuration.count_edge_rules` counts these edge rules, so it has to change when
    # they do.

    domain = website.domain
    redirecting_domain = website.redirecting_domain

    groups: list[_Group] = [
        (
            t"Redirect {redirecting_domain:domain} to {domain:domain}",
            [
                make_redirect_edge_rule(
                    redirecting_domain,
                    domain,
                    except_acme_challenges=True,
                ),
            ],
        ),
        (
            t"Redirect the pull zone's b-cdn.net hostname to {domain:domain}",
            [
                make_redirect_edge_rule(system_hostname, domain),
            ],
        ),
    ]

    for extension, content_type in configuration.get_content_types().items():
        dot_extension = f".{extension}"

        groups.append(
            (
                t"Serve {dot_extension:extension} files as {content_type:content_type}",
                [make_content_type_edge_rule(extension, content_type)],
            ),
        )

    for extension in configuration.get_immutable():
        dot_extension = f".{extension}"

        groups.append(
            (
                t"Make {dot_extension:extension} files immutable",
                make_immutable_edge_rules(extension),
            ),
        )

    return groups


def _plan_removal(
    edge_rule: PullZoneEdgeRule,
    *,
    replaced: bool = False,
) -> PlannedChange:
    """
    Plan the removal of an unwanted edge rule.

    A replaced edge rule is still listed as removed, because it's gone once the plan is
    deployed. The change that replaces it is what removes it.

    Args:
        edge_rule: Edge rule to remove.
        replaced: Whether another edge rule replaces the edge rule in place, so it's
            already gone by the time this change is made.

    Returns:
        Planned change.
    """

    name = edge_rule.Description or edge_rule.Guid

    return PlannedChange(
        apply=_do_nothing
        if replaced
        else partial(_delete_edge_rule, guid=edge_rule.Guid),
        kind=Change.REMOVE,
        text=t'Remove edge rule "{name}"',
    )


def _put_edge_rules(
    bunny: Bunny,
    resources: Resources,
    *,
    configuration: Configuration,
    group: int,
    puts: Sequence[tuple[int, str | None]],
    website: Website,
) -> None:
    """
    Put some of a group's edge rules in a website's pull zone.

    Args:
        bunny: bunny.net API client.
        resources: The website's pull zone and storage zone.
        configuration: Hutch's configuration.
        group: Index of the group among the groups of edge rules Hutch wants.
        puts: Index of each edge rule to put, within its group, with the ID of the
            unwanted edge rule it replaces in place. An edge rule with no ID to replace
            is added.
        website: Website.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    # The edge rules are made again with the pull zone's real system hostname, which
    # isn't known when a change is planned for a pull zone that doesn't exist yet.
    pull_zone = resources.get_pull_zone()
    groups = _make_groups(configuration, website, get_system_hostname(pull_zone))
    _, edge_rules = groups[group]

    for index, replaced_guid in puts:
        if replaced_guid is None:
            bunny.add_edge_rule(pull_zone.Id, edge_rules[index])
        else:
            bunny.update_edge_rule(pull_zone.Id, replaced_guid, edge_rules[index])


def plan_edge_rules(
    configuration: Configuration,
    website: Website,
    pull_zone: PullZone | None,
) -> list[PlannedChange]:
    """
    Plan the changes that give a pull zone the edge rules Hutch wants, and no others.

    Missing edge rules are added, and every other edge rule that bunny.net allows to be
    deleted is removed. Unwanted redirects are removed before the redirects Hutch wants
    are added, because an old redirect and a new one can send visitors back and forth
    forever.

    A missing edge rule replaces an unwanted edge rule that isn't a redirect in place
    where it can, preferring an older version of itself, so the pull zone never has more
    edge rules than it started with or ends with, and stays under bunny.net's limit.
    Every other unwanted edge rule is removed last, so a file is never served without
    its edge rules.

    A group of edge rules is one change. It's an update if every missing edge rule
    replaces an older version of itself, and a creation otherwise.

    Args:
        configuration: Hutch's configuration.
        website: Website.
        pull_zone: The website's pull zone, if it has one.

    Returns:
        Planned changes, in the order to make them.
    """

    groups = _make_groups(
        configuration,
        website,
        get_system_hostname(pull_zone) if pull_zone else _UNKNOWN_SYSTEM_HOSTNAME,
    )

    match = match_edge_rules(
        (pull_zone.EdgeRules or []) if pull_zone else [],
        [edge_rule for _, edge_rules in groups for edge_rule in edge_rules],
    )

    redirects = [rule for rule in match.unwanted if rule.ActionType == REDIRECT]
    others = [rule for rule in match.unwanted if rule.ActionType != REDIRECT]

    replacements = pair_edge_rules(match.missing, others)
    replaced = [existing for _, existing in replacements]

    updated = [
        existing
        for edge_rule, existing in replacements
        if _is_older_version(existing, edge_rule)
    ]

    changes = [_plan_removal(edge_rule) for edge_rule in redirects]

    for group, (text, edge_rules) in enumerate(groups):
        missing = [
            (
                index,
                edge_rule,
                next(
                    (
                        existing
                        for candidate, existing in replacements
                        if candidate == edge_rule
                    ),
                    None,
                ),
            )
            for index, edge_rule in enumerate(edge_rules)
            if edge_rule in match.missing
        ]

        if not missing:
            continue

        updates = all(
            existing is not None and _is_older_version(existing, edge_rule)
            for _, edge_rule, existing in missing
        )

        changes.append(
            PlannedChange(
                apply=partial(
                    _put_edge_rules,
                    configuration=configuration,
                    group=group,
                    puts=tuple(
                        (index, existing.Guid if existing else None)
                        for index, _, existing in missing
                    ),
                    website=website,
                ),
                kind=Change.UPDATE if updates else Change.CREATE,
                text=text,
            ),
        )

    changes.extend(
        _plan_removal(edge_rule, replaced=edge_rule in replaced)
        for edge_rule in others
        if edge_rule not in updated
    )

    return changes
