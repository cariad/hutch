from hutch.printing import render
from hutch.problems import nameserver_lookup_failed


def test_explanation() -> None:
    """Test that `nameserver_lookup_failed` explains the problem."""

    problem = nameserver_lookup_failed(
        "cariad.engineering",
        "The DNS operation timed out.",
    )

    explanation = render(problem.explanation)

    expected = (
        "hutch needs to check cariad.engineering's nameservers, but couldn't look "
        "them up.\n"
        "\n"
        "The DNS operation timed out."
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `nameserver_lookup_failed` describes the resolution."""

    problem = nameserver_lookup_failed(
        "cariad.engineering",
        "The DNS operation timed out.",
    )

    resolution = render(problem.resolution)

    expected = (
        "1. Check your internet connection.\n"
        "2. Run hutch again.\n"
        "3. If it still fails, ask your domain registrar to check "
        "cariad.engineering's nameservers."
    )

    assert resolution == expected
