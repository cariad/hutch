from typing import Any

from hutch.problem import Problem


class ProblemFound(Exception):
    """Raised when a problem stops Hutch."""

    def __init__(self, problem: Problem) -> None:
        """
        Initialise the exception.

        Args:
            problem: Problem that stops Hutch.
        """

        self._problem = problem
        """Problem that stops Hutch."""

        super().__init__(problem.slug)

    def __reduce__(
        self,
    ) -> tuple[
        type[ProblemFound],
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
        """Problem that stops Hutch."""

        return self._problem
