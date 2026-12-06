from collections.abc import Sequence
from unittest.mock import Mock

from hutch.change import Change
from hutch.planned_change import PlannedChange
from hutch.printing import render
from hutch.resources import Resources


def apply_plan(
    plan: Sequence[PlannedChange],
    bunny: Mock,
    resources: Resources,
) -> None:
    """
    Make every change in a plan, in order.

    Args:
        plan: Planned changes.
        bunny: Mock bunny.net API client to make the changes with.
        resources: The website's pull zone and storage zone.
    """

    for change in plan:
        change.apply(bunny, resources)


def describe_plan(plan: Sequence[PlannedChange]) -> list[tuple[Change, str]]:
    """
    Describe a plan as the user reads it, without colour.

    Args:
        plan: Planned changes.

    Returns:
        The kind and unstyled text of each change, in order.
    """

    return [(change.kind, render(change.text)) for change in plan]
