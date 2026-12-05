from ansiscape import blue, bright_green, bright_red, single_underline, yellow
from pytest import CaptureFixture, raises

from hutch.problem import Problem
from hutch.step import print_fail, step


def test_print_fail(
    capsys: CaptureFixture[str],
    problem: Problem,
) -> None:
    """Test that `print_fail` prints the failure and problem to stderr."""

    print_fail(problem)
    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    url = blue("https://cariad.github.io/hutch/problems/no-dns-zone/")

    expected = (
        f" {bright_red('FAILED')}\n"
        "\n"
        f"{single_underline('PROBLEM:')}\n"
        "\n"
        f"{domain} has a problem.\n"
        "\n"
        f"{single_underline('RESOLUTION:')}\n"
        "\n"
        f"Fix {domain}.\n"
        "\n"
        f"{single_underline('MORE DETAILS:')}\n"
        "\n"
        f"{url}\n"
        "\n"
    )

    assert captured.err == expected


def test_step__fail(capsys: CaptureFixture[str]) -> None:
    """Test that `step` doesn't print "OK" when the step raises an exception."""

    with raises(ValueError), step("Checking cariad.engineering..."):
        raise ValueError

    captured = capsys.readouterr()

    assert captured.err == "Checking cariad.engineering..."


def test_step__ok(capsys: CaptureFixture[str]) -> None:
    """Test that `step` prints "OK" after its text when the step succeeds."""

    with step("Checking cariad.engineering..."):
        pass

    captured = capsys.readouterr()
    expected = f"Checking cariad.engineering... {bright_green('OK')}\n"

    assert captured.err == expected
