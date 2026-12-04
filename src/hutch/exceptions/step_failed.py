from typing import Any

from hutch.problem_slug import ProblemSlug


class StepFailed(Exception):
    """Raised when a problem prevents a step from completing."""

    def __init__(self, problem: ProblemSlug) -> None:
        """
        Initialise the exception.

        Args:
            problem: Problem that prevented the step from completing.
        """

        self._problem = problem
        """Problem that prevented the step from completing."""

        super().__init__(problem)

    def __reduce__(
        self,
    ) -> tuple[
        type[StepFailed],
        tuple[ProblemSlug],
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
    def problem(self) -> ProblemSlug:
        """Problem that prevented the step from completing."""

        return self._problem
