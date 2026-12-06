from unittest.mock import Mock, call

from ansiscape import bright_green, yellow
from pytest import CaptureFixture, mark, param

from hutch.configuration import Configuration
from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.models import PullZone, PullZoneEdgeRule
from hutch.stages import ensure_edge_rules
from hutch.website import Website
from tests.models import make_edge_rule


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_ensure_edge_rules(
    capsys: CaptureFixture[str],
    deploy: bool,
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` changes nothing when the pull zone has exactly Hutch's edge rules."""

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        pull_zone,
        deploy=deploy,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    expected = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_edge_rules__deploy_added_content_type(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` adds one edge rule for a content type added to the configuration."""

    configuration = Configuration(
        content_types={
            "mjs": "text/javascript",
        },
    )

    ensure_edge_rules(
        mock_bunny,
        configuration,
        website,
        pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.add_edge_rule(
            456,
            make_content_type_edge_rule("mjs", "text/javascript"),
        ),
    ]

    expected_err = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.mjs')} files as {yellow('text/javascript')}... "
        f"{bright_green('CREATED')}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_copy(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` removes a copy of one of Hutch's edge rules."""

    copy = edge_rules[2].model_copy(update={"Guid": "guid-10"})

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": [*edge_rules, copy]}),
        deploy=True,
    )

    expected = [
        call.delete_edge_rule(456, "guid-10"),
    ]

    assert mock_bunny.method_calls == expected


def test_ensure_edge_rules__deploy_does_more(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` updates edge rules that do more than Hutch's own in place."""

    changed = [
        *edge_rules[:7],
        edge_rules[7].model_copy(update={"ActionParameter3": "extra"}),
        edge_rules[8].model_copy(update={"ExtraActions": [{"ActionType": 4}]}),
    ]

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": changed}),
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    in_pull_zone, in_browsers = make_immutable_edge_rules("woff2")

    expected_calls = [
        call.update_edge_rule(456, "guid-8", in_pull_zone),
        call.update_edge_rule(456, "guid-9", in_browsers),
    ]

    expected_err = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {bright_green('UPDATED')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_fewer_missing(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` replaces one unwanted edge rule in place and removes the other."""

    in_pull_zone, in_browsers = make_immutable_edge_rules("js")

    deployed = pull_zone.model_copy(
        update={
            "EdgeRules": [
                *edge_rules,
                make_edge_rule(in_pull_zone, "guid-10"),
                make_edge_rule(in_browsers, "guid-11"),
            ],
        },
    )

    configuration = Configuration(
        content_types={
            "mjs": "text/javascript",
        },
    )

    ensure_edge_rules(
        mock_bunny,
        configuration,
        website,
        deployed,
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")
    removed = bright_green("REMOVED")

    expected_calls = [
        call.update_edge_rule(
            456,
            "guid-10",
            make_content_type_edge_rule("mjs", "text/javascript"),
        ),
        call.delete_edge_rule(456, "guid-11"),
    ]

    expected_err = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.mjs')} files as {yellow('text/javascript')}... "
        f"{bright_green('CREATED')}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
        'Removing edge rule "Cache .js files for a year in the pull zone"... '
        f"{removed}\n"
        f'Removing edge rule "Cache .js files for a year in browsers"... {removed}\n'
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_hand_made(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` removes hand-made edge rules, redirects first."""

    hand_made = [
        make_edge_rule(
            make_content_type_edge_rule("html", "text/plain").model_copy(
                update={"Description": None},
            ),
            "guid-10",
        ),
        make_edge_rule(
            make_redirect_edge_rule("cariad.engineering", "example.com").model_copy(
                update={"Description": "Hand-made"},
            ),
            "guid-11",
        ),
    ]

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": [*hand_made, *edge_rules]}),
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")
    removed = bright_green("REMOVED")

    expected_calls = [
        call.delete_edge_rule(456, "guid-11"),
        call.delete_edge_rule(456, "guid-10"),
    ]

    expected_err = (
        f'Removing edge rule "Hand-made"... {removed}\n'
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
        f'Removing edge rule "guid-10"... {removed}\n'
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_more_missing(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` replaces an unwanted edge rule in place and adds the other missing one."""

    deployed = pull_zone.model_copy(
        update={
            "EdgeRules": [
                *edge_rules,
                make_edge_rule(make_immutable_edge_rules("js")[0], "guid-10"),
            ],
        },
    )

    configuration = Configuration(
        immutable={
            "png",
        },
    )

    ensure_edge_rules(
        mock_bunny,
        configuration,
        website,
        deployed,
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.update_edge_rule(456, "guid-10", make_immutable_edge_rules("png")[0]),
        call.add_edge_rule(456, make_immutable_edge_rules("png")[1]),
    ]

    expected_err = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.png')} files immutable... {bright_green('CREATED')}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
        'Removing edge rule "Cache .js files for a year in the pull zone"... '
        f"{bright_green('REMOVED')}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` adds all nine edge rules to a new pull zone, in order."""

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        new_pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    created = bright_green("CREATED")
    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.add_edge_rule(
            456,
            make_redirect_edge_rule(
                "www.cariad.engineering",
                "cariad.engineering",
                except_acme_challenges=True,
            ),
        ),
        call.add_edge_rule(
            456,
            make_redirect_edge_rule(
                "cariad-engineering-20261205123456.b-cdn.net",
                "cariad.engineering",
            ),
        ),
        call.add_edge_rule(
            456,
            make_content_type_edge_rule("webmanifest", "application/manifest+json"),
        ),
        call.add_edge_rule(456, make_immutable_edge_rules("css")[0]),
        call.add_edge_rule(456, make_immutable_edge_rules("css")[1]),
        call.add_edge_rule(456, make_immutable_edge_rules("webp")[0]),
        call.add_edge_rule(456, make_immutable_edge_rules("webp")[1]),
        call.add_edge_rule(456, make_immutable_edge_rules("woff2")[0]),
        call.add_edge_rule(456, make_immutable_edge_rules("woff2")[1]),
    ]

    expected_err = (
        f"Redirecting {redirecting_domain} to {domain}... {created}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {created}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {created}\n"
        f"Making {yellow('.css')} files immutable... {created}\n"
        f"Making {yellow('.webp')} files immutable... {created}\n"
        f"Making {yellow('.woff2')} files immutable... {created}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_no_edge_rules(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` adds all nine edge rules to a pull zone that lists none."""

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        new_pull_zone.model_copy(update={"EdgeRules": None}),
        deploy=True,
    )

    assert mock_bunny.add_edge_rule.call_count == 9


def test_ensure_edge_rules__deploy_one_of_pair_missing(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` adds only the missing one of an immutable extension's two edge rules."""

    unfinished = pull_zone.model_copy(
        update={"EdgeRules": [*edge_rules[:4], *edge_rules[5:]]},
    )

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        unfinished,
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    expected_calls = [
        call.add_edge_rule(456, make_immutable_edge_rules("css")[1]),
    ]

    expected_err = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {bright_green('CREATED')}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_read_only(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` leaves alone an edge rule that bunny.net refuses to delete."""

    read_only = make_edge_rule(
        make_content_type_edge_rule("html", "text/plain"),
        "guid-10",
        read_only=True,
    )

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": [*edge_rules, read_only]}),
        deploy=True,
    )

    assert mock_bunny.method_calls == []


def test_ensure_edge_rules__deploy_removed_immutable(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` replaces both edge rules of an extension removed from the configuration with an added extension's, in place."""

    in_pull_zone, in_browsers = make_immutable_edge_rules("js")

    deployed = pull_zone.model_copy(
        update={
            "EdgeRules": [
                *edge_rules,
                make_edge_rule(in_pull_zone, "guid-10"),
                make_edge_rule(in_browsers, "guid-11"),
            ],
        },
    )

    configuration = Configuration(
        immutable={
            "png",
        },
    )

    ensure_edge_rules(
        mock_bunny,
        configuration,
        website,
        deployed,
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")
    removed = bright_green("REMOVED")

    expected_calls = [
        call.update_edge_rule(456, "guid-10", make_immutable_edge_rules("png")[0]),
        call.update_edge_rule(456, "guid-11", make_immutable_edge_rules("png")[1]),
    ]

    expected_err = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.png')} files immutable... {bright_green('CREATED')}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
        'Removing edge rule "Cache .js files for a year in the pull zone"... '
        f"{removed}\n"
        f'Removing edge rule "Cache .js files for a year in browsers"... {removed}\n'
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__deploy_www(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website_www: Website,
) -> None:
    """Test that `ensure_edge_rules` removes both stale redirects before adding the new ones when the domains have swapped."""

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website_www,
        pull_zone,
        deploy=True,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    created = bright_green("CREATED")
    domain = yellow("www.cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("cariad.engineering")
    removed = bright_green("REMOVED")

    expected_calls = [
        call.delete_edge_rule(456, "guid-1"),
        call.delete_edge_rule(456, "guid-2"),
        call.add_edge_rule(
            456,
            make_redirect_edge_rule(
                "cariad.engineering",
                "www.cariad.engineering",
                except_acme_challenges=True,
            ),
        ),
        call.add_edge_rule(
            456,
            make_redirect_edge_rule(
                "cariad-engineering-20261205123456.b-cdn.net",
                "www.cariad.engineering",
            ),
        ),
    ]

    expected_err = (
        'Removing edge rule "Redirect www.cariad.engineering to '
        f'cariad.engineering"... {removed}\n'
        'Removing edge rule "Redirect cariad-engineering-20261205123456.b-cdn.net '
        f'to cariad.engineering"... {removed}\n'
        f"Redirecting {redirecting_domain} to {domain}... {created}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {created}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
    )

    assert captured.err == expected_err
    assert mock_bunny.method_calls == expected_calls


def test_ensure_edge_rules__preview_does_more(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` previews updating edge rules that do more than Hutch's own without updating them."""

    changed = [
        *edge_rules[:7],
        edge_rules[7].model_copy(update={"ActionParameter3": "extra"}),
        edge_rules[8].model_copy(update={"ExtraActions": [{"ActionType": 4}]}),
    ]

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": changed}),
        deploy=False,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")

    expected = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {yellow('WOULD UPDATE')}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_edge_rules__preview_new(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` previews adding every edge rule without adding any."""

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        new_pull_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    redirecting_domain = yellow("www.cariad.engineering")
    would_create = yellow("WOULD CREATE")

    expected = (
        f"Redirecting {redirecting_domain} to {domain}... {would_create}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {would_create}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... "
        f"{would_create}\n"
        f"Making {yellow('.css')} files immutable... {would_create}\n"
        f"Making {yellow('.webp')} files immutable... {would_create}\n"
        f"Making {yellow('.woff2')} files immutable... {would_create}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_edge_rules__preview_removed_immutable(
    capsys: CaptureFixture[str],
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website: Website,
) -> None:
    """Test that `ensure_edge_rules` previews removing an extension's edge rules without removing them."""

    in_pull_zone, in_browsers = make_immutable_edge_rules("js")

    deployed = pull_zone.model_copy(
        update={
            "EdgeRules": [
                *edge_rules,
                make_edge_rule(in_pull_zone, "guid-10"),
                make_edge_rule(in_browsers, "guid-11"),
            ],
        },
    )

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website,
        deployed,
        deploy=False,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("www.cariad.engineering")
    would_remove = yellow("WOULD REMOVE")

    expected = (
        f"Redirecting {redirecting_domain} to {domain}... {ok}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {ok}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
        'Removing edge rule "Cache .js files for a year in the pull zone"... '
        f"{would_remove}\n"
        'Removing edge rule "Cache .js files for a year in browsers"... '
        f"{would_remove}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []


def test_ensure_edge_rules__preview_www(
    capsys: CaptureFixture[str],
    mock_bunny: Mock,
    pull_zone: PullZone,
    website_www: Website,
) -> None:
    """Test that `ensure_edge_rules` previews swapping the redirects without changing them."""

    ensure_edge_rules(
        mock_bunny,
        Configuration(),
        website_www,
        pull_zone,
        deploy=False,
    )

    captured = capsys.readouterr()

    content_type = yellow("application/manifest+json")
    domain = yellow("www.cariad.engineering")
    ok = bright_green("OK")
    redirecting_domain = yellow("cariad.engineering")
    would_create = yellow("WOULD CREATE")
    would_remove = yellow("WOULD REMOVE")

    expected = (
        'Removing edge rule "Redirect www.cariad.engineering to '
        f'cariad.engineering"... {would_remove}\n'
        'Removing edge rule "Redirect cariad-engineering-20261205123456.b-cdn.net '
        f'to cariad.engineering"... {would_remove}\n'
        f"Redirecting {redirecting_domain} to {domain}... {would_create}\n"
        f"Redirecting b-cdn.net hostname to {domain}... {would_create}\n"
        f"Serving {yellow('.webmanifest')} files as {content_type}... {ok}\n"
        f"Making {yellow('.css')} files immutable... {ok}\n"
        f"Making {yellow('.webp')} files immutable... {ok}\n"
        f"Making {yellow('.woff2')} files immutable... {ok}\n"
    )

    assert captured.err == expected
    assert mock_bunny.method_calls == []
