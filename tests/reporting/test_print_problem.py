from ansiscape import blue, single_underline, yellow
from pytest import CaptureFixture

from hutch.problem import Problem
from hutch.reporting import print_problem


def test_print_problem(
    capsys: CaptureFixture[str],
    problem: Problem,
) -> None:
    """Test that `print_problem` prints the problem to stderr."""

    print_problem(problem)
    captured = capsys.readouterr()

    domain = yellow("cariad.engineering")
    url = blue("https://cariad.github.io/hutch/problems/no-dns-zone/")

    expected = (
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
    assert captured.out == ""
