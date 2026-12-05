import sys
from collections.abc import Generator
from contextlib import contextmanager

from ansiscape import blue, bright_green, bright_red, single_underline

from hutch.printing import COLOR, render
from hutch.problem import Problem


def print_fail(problem: Problem) -> None:
    """
    Print a step failure message.

    Args:
        problem: The problem that failed the step.
    """

    print(f" {bright_red('FAILED')}")

    print()
    print(single_underline("PROBLEM:"))
    print()

    print(
        render(problem.explanation, COLOR),
        file=sys.stderr,
    )

    print()
    print(single_underline("RESOLUTION:"))
    print()

    print(
        render(problem.resolution, COLOR),
        file=sys.stderr,
    )

    print()
    print(single_underline("MORE DETAILS:"))
    print()

    print(
        blue(f"https://cariad.github.io/hutch/problems/{problem.slug}/"),
        file=sys.stderr,
    )

    print()


@contextmanager
def step(text: str) -> Generator[None]:
    """
    Wrap a step with a printed task-list item.

    Args:
        text: Task text.
    """

    print(text, end="")
    yield
    print(f" {bright_green('OK')}")
