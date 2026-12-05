from hutch.printing import COLOR, render
from hutch.problem_slug import ProblemSlug
from hutch.problems import nameservers_not_set
from hutch.return_code import ReturnCode


def test_explanation() -> None:
    """Test that `nameservers_not_set` explains the problem."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=("ns1.example.com", "ns2.example.com"),
    )

    explanation = render(problem.explanation)

    expected = (
        "hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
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
        "hutch needs cariad.engineering to use the nameservers coco.bunny.net and "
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
        "3. Run hutch again."
    )

    assert resolution == expected


def test_return_code() -> None:
    """Test that `nameservers_not_set` has the return code for wrong nameservers."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=("ns1.example.com", "ns2.example.com"),
    )

    assert problem.exit_code == ReturnCode.NAMESERVERS_NOT_SET


def test_slug() -> None:
    """Test that `nameservers_not_set` has the slug of its documentation page."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=("ns1.example.com", "ns2.example.com"),
    )

    assert problem.slug is ProblemSlug.NAMESERVERS_NOT_SET


def test_styles() -> None:
    """Test that `nameservers_not_set` only uses styles that exist."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=("ns1.example.com", "ns2.example.com"),
    )

    render(problem.explanation, COLOR)
    render(problem.resolution, COLOR)


def test_styles__no_nameservers() -> None:
    """Test that `nameservers_not_set` without nameservers only uses styles that exist."""

    problem = nameservers_not_set(
        domain="cariad.engineering",
        expected=("coco.bunny.net", "kiki.bunny.net"),
        live=(),
    )

    render(problem.explanation, COLOR)
