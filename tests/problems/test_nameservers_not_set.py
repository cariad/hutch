from hutch.printing import render
from hutch.problems import nameservers_not_set


def test_explanation() -> None:
    """Test that `nameservers_not_set` explains the problem."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=("ns1.example.com", "ns2.example.com"),
    )

    explanation = render(problem.explanation)

    expected = (
        "Hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
        "kiki.bunny.net, but it uses ns1.example.com and ns2.example.com."
    )

    assert explanation == expected


def test_explanation__no_nameservers() -> None:
    """Test that `nameservers_not_set` explains a domain with no nameservers."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=(),
    )

    explanation = render(problem.explanation)

    expected = (
        "Hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
        "kiki.bunny.net, but it doesn't have any."
    )

    assert explanation == expected


def test_resolution() -> None:
    """Test that `nameservers_not_set` describes the resolution."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=("ns1.example.com", "ns2.example.com"),
    )

    resolution = render(problem.resolution)

    expected = (
        "1. At your domain registrar, set cariad.engineering's nameservers to "
        "coco.bunny.net and kiki.bunny.net.\n"
        "2. Wait 48 hours for the change to take effect.\n"
        "3. Run Hutch again."
    )

    assert resolution == expected
