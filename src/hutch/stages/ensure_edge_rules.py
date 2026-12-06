from collections.abc import Sequence

from ansiscape import yellow

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.configuration import Configuration
from hutch.edge_rules import (
    REDIRECT,
    EdgeRuleMatch,
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
    match_edge_rules,
)
from hutch.hostnames import get_system_hostname
from hutch.models import AddPullZoneEdgeRule, PullZone, PullZoneEdgeRule
from hutch.printing import COLOR
from hutch.step import step
from hutch.website import Website


def _add(
    bunny: Bunny,
    pull_zone: PullZone,
    match: EdgeRuleMatch,
    text: str,
    edge_rules: Sequence[AddPullZoneEdgeRule],
    *,
    deploy: bool,
) -> None:
    """
    Add whichever of a step's edge rules a pull zone is missing.

    Args:
        bunny: bunny.net API client.
        pull_zone: Pull zone.
        match: How the pull zone's edge rules compare with the ones Hutch wants.
        text: Task text.
        edge_rules: The step's edge rules.
        deploy: Whether to make changes. They're only previewed otherwise.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    with step(text, deploy=deploy) as adding:
        for edge_rule in edge_rules:
            if edge_rule in match.missing and adding.should(Change.CREATE):
                bunny.add_edge_rule(pull_zone.Id, edge_rule)


def _remove(
    bunny: Bunny,
    pull_zone: PullZone,
    edge_rules: Sequence[PullZoneEdgeRule],
    *,
    deploy: bool,
) -> None:
    """
    Remove edge rules from a pull zone, with a step for each.

    Args:
        bunny: bunny.net API client.
        pull_zone: Pull zone.
        edge_rules: Edge rules to remove.
        deploy: Whether to make changes. They're only previewed otherwise.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    for edge_rule in edge_rules:
        with step(
            f'Removing edge rule "{edge_rule.Description or edge_rule.Guid}"...',
            deploy=deploy,
        ) as removing:
            if removing.should(Change.REMOVE):
                bunny.delete_edge_rule(pull_zone.Id, edge_rule.Guid)


def ensure_edge_rules(
    bunny: Bunny,
    configuration: Configuration,
    website: Website,
    pull_zone: PullZone,
    *,
    deploy: bool,
) -> None:
    """
    Make sure a pull zone has the edge rules Hutch wants, and no others.

    Missing edge rules are added, and every other edge rule that bunny.net allows
    to be deleted is removed. Unwanted
    redirects are removed before the redirects Hutch wants are added, because an
    old redirect and a new one can send visitors back and forth forever. Every
    other unwanted edge rule is removed last, so a file is never served without
    its edge rules.

    Args:
        bunny: bunny.net API client.
        configuration: Hutch's configuration.
        website: Website.
        pull_zone: The website's pull zone.
        deploy: Whether to make changes. They're only previewed otherwise.

    Raises:
        BunnyError: The bunny.net API failed or did something unexpected.
    """

    color_domain = COLOR["domain"](website.domain)
    color_redirecting_domain = COLOR["domain"](website.redirecting_domain)

    steps: list[tuple[str, Sequence[AddPullZoneEdgeRule]]] = [
        (
            f"Redirecting {color_redirecting_domain} to {color_domain}...",
            [
                make_redirect_edge_rule(
                    website.redirecting_domain,
                    website.domain,
                    except_acme_challenges=True,
                ),
            ],
        ),
        (
            f"Redirecting b-cdn.net hostname to {color_domain}...",
            [
                make_redirect_edge_rule(
                    get_system_hostname(pull_zone),
                    website.domain,
                ),
            ],
        ),
    ]

    for extension, content_type in configuration.get_content_types().items():
        steps.append(
            (
                f"Serving {yellow(f'.{extension}')} files as {yellow(content_type)}...",
                [make_content_type_edge_rule(extension, content_type)],
            ),
        )

    for extension in configuration.get_immutable():
        steps.append(
            (
                f"Making {yellow(f'.{extension}')} files immutable...",
                make_immutable_edge_rules(extension),
            ),
        )

    match = match_edge_rules(
        pull_zone.EdgeRules or [],
        [edge_rule for _, edge_rules in steps for edge_rule in edge_rules],
    )

    redirects = [rule for rule in match.unwanted if rule.ActionType == REDIRECT]
    others = [rule for rule in match.unwanted if rule.ActionType != REDIRECT]

    _remove(bunny, pull_zone, redirects, deploy=deploy)

    for text, edge_rules in steps:
        _add(bunny, pull_zone, match, text, edge_rules, deploy=deploy)

    _remove(bunny, pull_zone, others, deploy=deploy)
