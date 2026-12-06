from unittest.mock import Mock, call

from hutch.change import Change
from hutch.configuration import Configuration
from hutch.edge_rules import (
    make_content_type_edge_rule,
    make_immutable_edge_rules,
    make_redirect_edge_rule,
)
from hutch.models import PullZone, PullZoneEdgeRule, StorageZone
from hutch.resources import Resources
from hutch.stages import plan_edge_rules
from hutch.website import Website
from tests.models import make_edge_rule
from tests.plans import apply_plan, describe_plan


def test_plan_edge_rules(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` plans nothing when the pull zone has exactly Hutch's edge rules."""

    plan = plan_edge_rules(Configuration(), website, pull_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    assert described == []
    assert mock_bunny.method_calls == []


def test_plan_edge_rules__added_content_type(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` adds one edge rule for a content type added to the configuration."""

    configuration = Configuration(
        content_types={
            "mjs": "text/javascript",
        },
    )

    plan = plan_edge_rules(configuration, website, pull_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Serve .mjs files as text/javascript"),
    ]

    expected_calls = [
        call.add_edge_rule(
            456,
            make_content_type_edge_rule("mjs", "text/javascript"),
        ),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__copy(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` removes a copy of one of Hutch's edge rules."""

    copy = edge_rules[2].model_copy(update={"Guid": "guid-10"})

    plan = plan_edge_rules(
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": [*edge_rules, copy]}),
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (
            Change.REMOVE,
            'Remove edge rule "Serve .webmanifest files as application/manifest+json"',
        ),
    ]

    expected_calls = [
        call.delete_edge_rule(456, "guid-10"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__does_more(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` updates edge rules that do more than Hutch's own in place, as one update."""

    changed = [
        *edge_rules[:7],
        edge_rules[7].model_copy(update={"ActionParameter3": "extra"}),
        edge_rules[8].model_copy(update={"ExtraActions": [{"ActionType": 4}]}),
    ]

    plan = plan_edge_rules(
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": changed}),
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    in_pull_zone, in_browsers = make_immutable_edge_rules("woff2")

    expected = [
        (Change.UPDATE, "Make .woff2 files immutable"),
    ]

    expected_calls = [
        call.update_edge_rule(456, "guid-8", in_pull_zone),
        call.update_edge_rule(456, "guid-9", in_browsers),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__fewer_missing(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` replaces one unwanted edge rule in place and removes the other last."""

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

    plan = plan_edge_rules(configuration, website, deployed)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Serve .mjs files as text/javascript"),
        (
            Change.REMOVE,
            'Remove edge rule "Cache .js files for a year in the pull zone"',
        ),
        (Change.REMOVE, 'Remove edge rule "Cache .js files for a year in browsers"'),
    ]

    expected_calls = [
        call.update_edge_rule(
            456,
            "guid-10",
            make_content_type_edge_rule("mjs", "text/javascript"),
        ),
        call.delete_edge_rule(456, "guid-11"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__hand_made(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` removes hand-made edge rules, redirects first, and names one without a description by its ID."""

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

    plan = plan_edge_rules(
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": [*hand_made, *edge_rules]}),
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.REMOVE, 'Remove edge rule "Hand-made"'),
        (Change.REMOVE, 'Remove edge rule "guid-10"'),
    ]

    expected_calls = [
        call.delete_edge_rule(456, "guid-11"),
        call.delete_edge_rule(456, "guid-10"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__more_missing(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` replaces an unwanted edge rule in place and adds the other missing one."""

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

    plan = plan_edge_rules(configuration, website, deployed)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    in_pull_zone, in_browsers = make_immutable_edge_rules("png")

    expected = [
        (Change.CREATE, "Make .png files immutable"),
        (
            Change.REMOVE,
            'Remove edge rule "Cache .js files for a year in the pull zone"',
        ),
    ]

    expected_calls = [
        call.update_edge_rule(456, "guid-10", in_pull_zone),
        call.add_edge_rule(456, in_browsers),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__new_pull_zone(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` adds all nine edge rules to a new pull zone, in order."""

    resources = Resources(
        pull_zone=new_pull_zone,
        storage_zone=new_storage_zone,
    )

    plan = plan_edge_rules(Configuration(), website, new_pull_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Redirect www.cariad.engineering to cariad.engineering"),
        (
            Change.CREATE,
            "Redirect the pull zone's b-cdn.net hostname to cariad.engineering",
        ),
        (Change.CREATE, "Serve .webmanifest files as application/manifest+json"),
        (Change.CREATE, "Make .css files immutable"),
        (Change.CREATE, "Make .webp files immutable"),
        (Change.CREATE, "Make .woff2 files immutable"),
    ]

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

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__no_edge_rules(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` adds all nine edge rules to a pull zone that lists none."""

    resources = Resources(
        pull_zone=new_pull_zone,
        storage_zone=new_storage_zone,
    )

    plan = plan_edge_rules(
        Configuration(),
        website,
        new_pull_zone.model_copy(update={"EdgeRules": None}),
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    add_edge_rule_count = mock_bunny.add_edge_rule.call_count
    call_count = len(mock_bunny.method_calls)

    expected = [
        (Change.CREATE, "Redirect www.cariad.engineering to cariad.engineering"),
        (
            Change.CREATE,
            "Redirect the pull zone's b-cdn.net hostname to cariad.engineering",
        ),
        (Change.CREATE, "Serve .webmanifest files as application/manifest+json"),
        (Change.CREATE, "Make .css files immutable"),
        (Change.CREATE, "Make .webp files immutable"),
        (Change.CREATE, "Make .woff2 files immutable"),
    ]

    assert add_edge_rule_count == 9
    assert call_count == 9
    assert described == expected


def test_plan_edge_rules__no_pull_zone(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    new_storage_zone: StorageZone,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` plans without a pull zone, then redirects the system hostname of the pull zone that was created."""

    resources = Resources(
        pull_zone=new_pull_zone,
        storage_zone=new_storage_zone,
    )

    plan = plan_edge_rules(Configuration(), website, None)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Redirect www.cariad.engineering to cariad.engineering"),
        (
            Change.CREATE,
            "Redirect the pull zone's b-cdn.net hostname to cariad.engineering",
        ),
        (Change.CREATE, "Serve .webmanifest files as application/manifest+json"),
        (Change.CREATE, "Make .css files immutable"),
        (Change.CREATE, "Make .webp files immutable"),
        (Change.CREATE, "Make .woff2 files immutable"),
    ]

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

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__older_version_and_missing(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` creates a group when one of its edge rules replaces an older version of itself and the other is added."""

    changed = [
        *edge_rules[:7],
        edge_rules[7].model_copy(update={"ActionParameter3": "extra"}),
    ]

    plan = plan_edge_rules(
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": changed}),
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    in_pull_zone, in_browsers = make_immutable_edge_rules("woff2")

    expected = [
        (Change.CREATE, "Make .woff2 files immutable"),
    ]

    expected_calls = [
        call.update_edge_rule(456, "guid-8", in_pull_zone),
        call.add_edge_rule(456, in_browsers),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__one_of_pair_missing(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` adds only the missing one of an immutable extension's two edge rules."""

    unfinished = pull_zone.model_copy(
        update={"EdgeRules": [*edge_rules[:4], *edge_rules[5:]]},
    )

    plan = plan_edge_rules(Configuration(), website, unfinished)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Make .css files immutable"),
    ]

    expected_calls = [
        call.add_edge_rule(456, make_immutable_edge_rules("css")[1]),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__read_only(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` leaves alone an edge rule that bunny.net refuses to delete."""

    read_only = make_edge_rule(
        make_content_type_edge_rule("html", "text/plain"),
        "guid-10",
        read_only=True,
    )

    plan = plan_edge_rules(
        Configuration(),
        website,
        pull_zone.model_copy(update={"EdgeRules": [*edge_rules, read_only]}),
    )

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    assert described == []
    assert mock_bunny.method_calls == []


def test_plan_edge_rules__removed_immutable(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` replaces both edge rules of an extension removed from the configuration with an added extension's, in place, and removes neither again."""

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

    plan = plan_edge_rules(configuration, website, deployed)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (Change.CREATE, "Make .png files immutable"),
        (
            Change.REMOVE,
            'Remove edge rule "Cache .js files for a year in the pull zone"',
        ),
        (Change.REMOVE, 'Remove edge rule "Cache .js files for a year in browsers"'),
    ]

    expected_calls = [
        call.update_edge_rule(456, "guid-10", make_immutable_edge_rules("png")[0]),
        call.update_edge_rule(456, "guid-11", make_immutable_edge_rules("png")[1]),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__unwanted_immutable(
    edge_rules: list[PullZoneEdgeRule],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_edge_rules` removes both edge rules of an extension removed from the configuration when nothing replaces them."""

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

    plan = plan_edge_rules(Configuration(), website, deployed)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (
            Change.REMOVE,
            'Remove edge rule "Cache .js files for a year in the pull zone"',
        ),
        (Change.REMOVE, 'Remove edge rule "Cache .js files for a year in browsers"'),
    ]

    expected_calls = [
        call.delete_edge_rule(456, "guid-10"),
        call.delete_edge_rule(456, "guid-11"),
    ]

    assert described == expected
    assert mock_bunny.method_calls == expected_calls


def test_plan_edge_rules__www(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website_www: Website,
) -> None:
    """Test that `plan_edge_rules` removes both stale redirects before adding the new ones when the domains have swapped."""

    plan = plan_edge_rules(Configuration(), website_www, pull_zone)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected = [
        (
            Change.REMOVE,
            'Remove edge rule "Redirect www.cariad.engineering to cariad.engineering"',
        ),
        (
            Change.REMOVE,
            (
                'Remove edge rule "Redirect '
                'cariad-engineering-20261205123456.b-cdn.net to cariad.engineering"'
            ),
        ),
        (Change.CREATE, "Redirect cariad.engineering to www.cariad.engineering"),
        (
            Change.CREATE,
            "Redirect the pull zone's b-cdn.net hostname to www.cariad.engineering",
        ),
    ]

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

    assert described == expected
    assert mock_bunny.method_calls == expected_calls
