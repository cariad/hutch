from typing import Any

from hutch.problem import Problem


class ProblemFound(Exception):
    """Raised when a problem prevents a website from being deployed."""

    def __init__(self, problem: Problem) -> None:
        """
        Initialise the exception.

        Args:
            problem: Problem that prevents the deployment.
        """

        self._problem = problem
        """Problem that prevents the deployment."""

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
        """Problem that prevents the deployment."""

        return self._problem
