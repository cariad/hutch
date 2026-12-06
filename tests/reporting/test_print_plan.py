from unittest.mock import Mock

from ansiscape import bright_green, bright_red, yellow
from pytest import CaptureFixture

from hutch.change import Change
from hutch.planned_change import PlannedChange
from hutch.reporting import print_plan


def test_print_plan(capsys: CaptureFixture[str]) -> None:
    """Test that `print_plan` prints each kind of change to stdout with its symbol."""

    apply = Mock()
    domain = "cariad.engineering"
    redirecting_domain = "www.cariad.engineering"

    plan = [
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
        PlannedChange(
            apply=apply,
            kind=Change.UPDATE,
            text=t"Enforce HTTPS on {domain:domain}",
        ),
    ]

    print_plan(domain, plan)
    captured = capsys.readouterr()

    expected = (
        f"Changes to {yellow('cariad.engineering')}:\n"
        "\n"
        f"  {bright_green('+')} Create a pull zone\n"
        f"  {bright_red('-')} Remove A record 192.0.2.1 from "
        f"{yellow('www.cariad.engineering')}\n"
        f"  {yellow('~')} Enforce HTTPS on {yellow('cariad.engineering')}\n"
        "\n"
    )

    assert apply.mock_calls == []
    assert captured.err == ""
    assert captured.out == expected
