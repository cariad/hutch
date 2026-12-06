from hutch.hostnames import has_custom_hostname
from hutch.models import PullZone


def test_has_custom_hostname(pull_zone: PullZone) -> None:
    """Test that `has_custom_hostname` finds a custom hostname among the hostnames."""

    assert has_custom_hostname(pull_zone) is True


def test_has_custom_hostname__empty(pull_zone: PullZone) -> None:
    """Test that `has_custom_hostname` finds none in an empty list of hostnames."""

    pull_zone = pull_zone.model_copy(
        update={
            "Hostnames": [],
        },
    )

    assert has_custom_hostname(pull_zone) is False


def test_has_custom_hostname__no_hostnames(pull_zone: PullZone) -> None:
    """Test that `has_custom_hostname` finds none when the pull zone has no hostnames."""

    pull_zone = pull_zone.model_copy(
        update={
            "Hostnames": None,
        },
    )

    assert has_custom_hostname(pull_zone) is False


def test_has_custom_hostname__system_only(new_pull_zone: PullZone) -> None:
    """Test that `has_custom_hostname` doesn't count the hostname bunny.net made."""

    assert has_custom_hostname(new_pull_zone) is False
