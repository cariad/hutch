from unittest.mock import Mock

from ansiscape import yellow
from pytest import CaptureFixture

from hutch.change import Change
from hutch.planned_change import PlannedChange
from hutch.reporting import print_progress


def test_print_progress(capsys: CaptureFixture[str]) -> None:
    """
    Test that `print_progress` prints the next change and its position in the plan.

    It prints to stderr.
    """

    apply = Mock()
    domain = "cariad.engineering"

    change = PlannedChange(
        apply=apply,
        kind=Change.UPDATE,
        text=t"Enforce HTTPS on {domain:domain}",
    )

    print_progress(2, 6, change)
    captured = capsys.readouterr()

    expected = f"[2/6] Enforce HTTPS on {yellow('cariad.engineering')}\n"

    assert apply.mock_calls == []
    assert captured.err == expected
    assert captured.out == ""
