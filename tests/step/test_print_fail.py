from ansiscape import bright_red
from pytest import CaptureFixture

from hutch.step import print_fail


def test_print_fail(capsys: CaptureFixture[str]) -> None:
    """Test that `print_fail` prints the failure to stderr."""

    print_fail()
    captured = capsys.readouterr()
    expected = f" {bright_red('FAILED')}\n\n"

    assert captured.err == expected
    assert captured.out == ""
