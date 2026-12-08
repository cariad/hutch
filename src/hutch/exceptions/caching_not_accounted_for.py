from hutch.exceptions.problem_found import ProblemFound


class CachingNotAccountedFor(ProblemFound):
    """Raised when files have extensions that the configuration doesn't account for."""
