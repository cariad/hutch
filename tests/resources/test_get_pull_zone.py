from pytest import raises

from hutch.models import PullZone
from hutch.resources import Resources


def test_get_pull_zone(pull_zone: PullZone, resources: Resources) -> None:
    """Test that `get_pull_zone` gives the website's pull zone."""

    actual = resources.get_pull_zone()

    assert actual == pull_zone


def test_get_pull_zone__no_pull_zone(missing_resources: Resources) -> None:
    """Test that `get_pull_zone` fails when the pull zone hasn't been created yet."""

    with raises(RuntimeError) as ex:
        missing_resources.get_pull_zone()

    assert str(ex.value) == "The pull zone hasn't been created yet"
