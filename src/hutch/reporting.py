import sys
from collections.abc import Sequence
from typing import TextIO

from ansiscape import blue, bright_green, bright_red, single_underline, yellow

from hutch.change import Change
from hutch.planned_change import PlannedChange
from hutch.printing import COLOR, render
from hutch.problem import Problem

_SYMBOLS = {
    Change.CREATE: str(bright_green("+")),
    Change.REMOVE: str(bright_red("-")),
    Change.UPDATE: str(yellow("~")),
}
"""The symbol that marks each kind of change in a list of changes."""


def _print_changes(changes: Sequence[PlannedChange], file: TextIO) -> None:
    """
    Print a list of changes, one to a line.

    Args:
        changes: Changes.
        file: Where to print the list.
    """

    for change in changes:
        print(
            f"  {_SYMBOLS[change.kind]} {render(change.text, COLOR)}",
            file=file,
        )


def print_failure(
    applied: Sequence[PlannedChange],
    failed: PlannedChange,
    reason: str,
) -> None:
    """
    Print a change that failed, and the changes deployed before it, to stderr.

    A change can take more than one request to bunny.net, so the change that
    failed might be partly deployed.

    Args:
        applied: The changes that were deployed before the failure, in order.
        failed: The change that failed.
        reason: Why the change failed.
    """

    print(file=sys.stderr)
    print("This change failed, and might be partly deployed:", file=sys.stderr)
    print(file=sys.stderr)
    _print_changes([failed], sys.stderr)
    print(file=sys.stderr)
    print(reason, file=sys.stderr)
    print(file=sys.stderr)

    if applied:
        print("These changes were deployed before it:", file=sys.stderr)
        print(file=sys.stderr)
        _print_changes(applied, sys.stderr)
        print(file=sys.stderr)

    print("Run Hutch again to see what's left.", file=sys.stderr)


def print_plan(domain: str, plan: Sequence[PlannedChange]) -> None:
    """
    Print the changes that a deployment will make to a website to stdout.

    Args:
        domain: The website's domain.
        plan: Planned changes, in the order they'll be made.
    """

    print(render(t"Changes to {domain:domain}:", COLOR))
    print()
    _print_changes(plan, sys.stdout)
    print(flush=True)


def print_progress(number: int, total: int, change: PlannedChange) -> None:
    """
    Print the change that a deployment is about to make to stderr.

    Args:
        number: The change's position in the plan, counting from 1.
        total: How many changes are in the plan.
        change: The change.
    """

    print(
        f"[{number}/{total}] {render(change.text, COLOR)}",
        file=sys.stderr,
        flush=True,
    )


def print_problem(problem: Problem) -> None:
    """
    Print a problem that prevented a deployment to stderr.

    Args:
        problem: Problem.
    """

    print(
        single_underline("PROBLEM:"),
        file=sys.stderr,
    )

    print(file=sys.stderr)

    print(
        render(problem.explanation, COLOR),
        file=sys.stderr,
    )

    print(file=sys.stderr)

    print(
        single_underline("RESOLUTION:"),
        file=sys.stderr,
    )

    print(file=sys.stderr)

    print(
        render(problem.resolution, COLOR),
        file=sys.stderr,
    )

    print(file=sys.stderr)

    print(
        single_underline("MORE DETAILS:"),
        file=sys.stderr,
    )

    print(file=sys.stderr)

    print(
        blue(f"https://cariad.github.io/hutch/problems/{problem.slug}/"),
        file=sys.stderr,
    )

    print(file=sys.stderr)
