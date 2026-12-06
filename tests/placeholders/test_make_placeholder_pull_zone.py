from hutch.models import PullZone, PullZoneSettings
from hutch.placeholders import make_placeholder_pull_zone


def test_make_placeholder_pull_zone(pull_zone_settings: PullZoneSettings) -> None:
    """Test that `make_placeholder_pull_zone` makes an empty pull zone with the settings."""

    pull_zone = make_placeholder_pull_zone(pull_zone_settings)

    expected = PullZone(
        **pull_zone_settings.model_dump(),
        EdgeRules=[],
        Hostnames=[],
        Id=0,
        Name="preview",
    )

    assert pull_zone == expected
