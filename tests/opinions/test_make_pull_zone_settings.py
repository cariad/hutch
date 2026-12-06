from hutch.models import PullZoneSettings
from hutch.opinions import make_pull_zone_settings
from tests import responses


def test_make_pull_zone_settings() -> None:
    """Test that `make_pull_zone_settings` makes the settings Hutch wants."""

    settings = make_pull_zone_settings(123)
    expected = PullZoneSettings.model_validate(responses.make_pull_zone_settings())

    assert settings == expected


def test_make_pull_zone_settings__storage_zone_id() -> None:
    """Test that `make_pull_zone_settings` makes the storage zone the origin."""

    settings = make_pull_zone_settings(789)

    assert settings.OriginType == 2
    assert settings.StorageZoneId == 789
