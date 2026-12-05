import sys
from collections.abc import Generator
from contextlib import contextmanager

from ansiscape import blue, bright_green, bright_red, single_underline

from hutch.printing import COLOR, render
from hutch.problem import Problem


def print_fail() -> None:
    """End a task-list item with a "failed" note."""

    print(
        f" {bright_red('FAILED')}",
        file=sys.stderr,
    )

    print(file=sys.stderr)


def print_problem(problem: Problem) -> None:
    """
    Print a step failure message to stderr.

    Args:
        problem: The problem that failed the step.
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


@contextmanager
def step(
    text: str,
    *,
    ok: str | None = None,
) -> Generator[None]:
    """
    Wrap a step with a task-list item printed to stderr.

    Args:
        text: Task text.
        ok: Text to show if the step passes.
    """

    print(
        text,
        end="",
        file=sys.stderr,
        flush=True,
    )

    yield

    print(
        f" {bright_green(ok or 'OK')}",
        file=sys.stderr,
    )
