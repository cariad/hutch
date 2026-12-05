from dataclasses import dataclass
from string.templatelib import Template

from hutch.problem_slug import ProblemSlug
from hutch.return_code import ReturnCode


@dataclass(frozen=True)
class Problem:
    """A problem that prevented a deployment, and how to resolve it."""

    exit_code: ReturnCode
    """Shell exit code."""

    explanation: Template
    """Short explanation of the problem."""

    resolution: Template
    """What the user needs to do to resolve the problem."""

    slug: ProblemSlug
    """Slug of the documentation page with more details."""
