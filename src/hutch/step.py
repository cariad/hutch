import sys
from collections.abc import Generator
from contextlib import contextmanager

from ansiscape import blue, bright_green, bright_red, single_underline, yellow

from hutch.change import Change
from hutch.printing import COLOR, render
from hutch.problem import Problem

_OUTCOMES = {
    Change.CREATE: ("CREATED", "WOULD CREATE"),
    Change.REMOVE: ("REMOVED", "WOULD REMOVE"),
    Change.UPDATE: ("UPDATED", "WOULD UPDATE"),
}
"""What to show for a change when it's made, and when it's only previewed."""


class Step:
    """A step of a deployment, which makes at most one kind of change."""

    def __init__(self, *, deploy: bool) -> None:
        """
        Initialise the step.

        Args:
            deploy: Whether the step makes its change. A step that doesn't only
                previews it.
        """

        self._change: Change | None = None
        """The kind of change the step needs to make, if any."""

        self._deploy = deploy
        """Whether the step makes its change."""

    @property
    def outcome(self) -> str:
        """What the step did, or would do if it weren't a preview, to show the user."""

        if self._change is None:
            return str(bright_green("OK"))

        made, previewed = _OUTCOMES[self._change]

        if self._deploy:
            return str(bright_green(made))

        return str(yellow(previewed))

    def should(self, change: Change) -> bool:
        """
        Note that the step needs to make a change, and ask whether to make it.

        Args:
            change: The kind of change the step needs to make.

        Returns:
            `True` if the step should make the change, or `False` if it's only
            previewing it.
        """

        self._change = change
        return self._deploy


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
    deploy: bool = True,
) -> Generator[Step]:
    """
    Wrap a step with a task-list item printed to stderr.

    The item ends with the step's outcome: "OK" if nothing needed to change,
    otherwise the change that was made or previewed.

    Args:
        text: Task text.
        deploy: Whether the step makes its change. A step that doesn't only
            previews it.

    Yields:
        The step, to ask whether to make a change.
    """

    print(
        text,
        end="",
        file=sys.stderr,
        flush=True,
    )

    current = Step(deploy=deploy)

    yield current

    print(
        f" {current.outcome}",
        file=sys.stderr,
    )
