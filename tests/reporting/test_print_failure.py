from unittest.mock import Mock

from ansiscape import bright_green, bright_red, yellow
from pytest import CaptureFixture

from hutch.change import Change
from hutch.planned_change import PlannedChange
from hutch.reporting import print_failure


def test_print_failure(capsys: CaptureFixture[str]) -> None:
    """
    Test that `print_failure` prints the failed change and those deployed before it.

    It prints to stderr.
    """

    apply = Mock()
    domain = "cariad.engineering"
    redirecting_domain = "www.cariad.engineering"

    applied = [
        PlannedChange(
            apply=apply,
            kind=Change.CREATE,
            text=t"Create a pull zone",
        ),
        PlannedChange(
            apply=apply,
            kind=Change.REMOVE,
            text=t"Remove A record 192.0.2.1 from {redirecting_domain:domain}",
        ),
    ]

    failed = PlannedChange(
        apply=apply,
        kind=Change.UPDATE,
        text=t"Enforce HTTPS on {domain:domain}",
    )

    print_failure(applied, failed, "bunny.net said no")
    captured = capsys.readouterr()

    expected = (
        "\n"
        "This change failed, and might be partly deployed:\n"
        "\n"
        f"  {yellow('~')} Enforce HTTPS on {yellow('cariad.engineering')}\n"
        "\n"
        "bunny.net said no\n"
        "\n"
        "These changes were deployed before it:\n"
        "\n"
        f"  {bright_green('+')} Create a pull zone\n"
        f"  {bright_red('-')} Remove A record 192.0.2.1 from "
        f"{yellow('www.cariad.engineering')}\n"
        "\n"
        "Run Hutch again to see what's left.\n"
    )

    assert apply.mock_calls == []
    assert captured.err == expected
    assert captured.out == ""


def test_print_failure__first_change(capsys: CaptureFixture[str]) -> None:
    """Test that `print_failure` lists no deployed changes when the first one failed."""

    apply = Mock()

    failed = PlannedChange(
        apply=apply,
        kind=Change.CREATE,
        text=t"Create a storage zone",
    )

    print_failure([], failed, "bunny.net said no")
    captured = capsys.readouterr()

    expected = (
        "\n"
        "This change failed, and might be partly deployed:\n"
        "\n"
        f"  {bright_green('+')} Create a storage zone\n"
        "\n"
        "bunny.net said no\n"
        "\n"
        "Run Hutch again to see what's left.\n"
    )

    assert apply.mock_calls == []
    assert captured.err == expected
    assert captured.out == ""
