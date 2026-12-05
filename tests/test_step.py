from ansiscape import blue, bright_green, bright_red, single_underline, yellow
from pytest import CaptureFixture, raises

from hutch.problem import Problem
from hutch.step import print_fail, step


def test_print_fail__stderr(capsys: CaptureFixture[str], problem: Problem) -> None:
    """Test that `print_fail` prints the problem's details to stderr."""

    print_fail(problem)

    domain = yellow("cariad.engineering")
    url = blue("https://cariad.github.io/hutch/problems/no-dns-zone/")

    expected = f"{domain} has a problem.\nFix {domain}.\n{url}\n"

    assert capsys.readouterr().err == expected


def test_print_fail__stdout(capsys: CaptureFixture[str], problem: Problem) -> None:
    """Test that `print_fail` prints the failure and headings to stdout."""

    print_fail(problem)

    expected = (
        f" {bright_red('FAILED')}\n"
        "\n"
        f"{single_underline('PROBLEM:')}\n"
        "\n"
        "\n"
        f"{single_underline('RESOLUTION:')}\n"
        "\n"
        "\n"
        f"{single_underline('MORE DETAILS:')}\n"
        "\n"
        "\n"
    )

    assert capsys.readouterr().out == expected


def test_step__fail(capsys: CaptureFixture[str]) -> None:
    """Test that `step` doesn't print "OK" when the step raises an exception."""

    with raises(ValueError), step("Checking cariad.engineering..."):
        raise ValueError

    assert capsys.readouterr().out == "Checking cariad.engineering..."


def test_step__ok(capsys: CaptureFixture[str]) -> None:
    """Test that `step` prints "OK" after its text when the step succeeds."""

    with step("Checking cariad.engineering..."):
        pass

    expected = f"Checking cariad.engineering... {bright_green('OK')}\n"

    assert capsys.readouterr().out == expected
