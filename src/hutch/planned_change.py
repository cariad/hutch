from collections.abc import Callable
from dataclasses import dataclass
from string.templatelib import Template

from hutch.bunny import Bunny
from hutch.change import Change
from hutch.resources import Resources


@dataclass(frozen=True)
class PlannedChange:
    """A change that a deployment will make to a website, and how to make it."""

    apply: Callable[[Bunny, Resources], None]
    """
    Makes the change.

    Takes the bunny.net API client, and the website's pull zone and storage zone
    as they are when the change is made.
    """

    kind: Change
    """The kind of change."""

    text: Template
    """What the change does, to show the user."""
