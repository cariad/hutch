from typing import Any

from hutch.problem import Problem


class StepFailed(Exception):
    """Raised when a problem prevents a step from completing."""

    def __init__(self, problem: Problem) -> None:
        """
        Initialise the exception.

        Args:
            problem: Problem that prevented the step from completing.
        """

        self._problem = problem
        """Problem that prevented the step from completing."""

        super().__init__(problem.slug)

    def __reduce__(
        self,
    ) -> tuple[
        type[StepFailed],
        tuple[Problem],
        dict[str, Any],
    ]:
        """
        Describe how to pickle the exception.

        Returns:
            Class, its initialisation arguments, and state to restore.
        """

        return (
            self.__class__,
            (self._problem,),
            self.__dict__,
        )

    @property
    def problem(self) -> Problem:
        """Problem that prevented the step from completing."""

        return self._problem
