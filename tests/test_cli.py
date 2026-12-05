from importlib.metadata import version
from unittest.mock import Mock

from ansiscape import yellow
from pytest import CaptureFixture, MonkeyPatch, raises

from hutch.cli import main
from hutch.exceptions import StepFailed
from hutch.problem import Problem
from hutch.return_code import ReturnCode


def test_help_flag_prints_help(capsys: CaptureFixture[str]) -> None:
    """Test that `--help` prints usage and exits successfully."""

    with raises(SystemExit) as exit_info:
        main(["--help"])

    captured = capsys.readouterr()

    assert exit_info.value.code == 0
    assert "usage: hutch" in captured.out


def test_no_arguments_fails(capsys: CaptureFixture[str]) -> None:
    """Test that running without arguments fails with a usage error."""

    with raises(SystemExit) as exit_info:
        main([])

    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert "usage: hutch" in captured.err
    assert "the following arguments are required: verb, domain" in captured.err


def test_version_flag_prints_version(capsys: CaptureFixture[str]) -> None:
    """Test that `--version` prints the version then exits successfully."""

    with raises(SystemExit) as exit_info:
        main(["--version"])

    captured = capsys.readouterr()

    assert exit_info.value.code == 0
    assert captured.out.strip() == version("hutch")


def test_no_api_key_returns_message(
    capsys: CaptureFixture[str],
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that a missing API key prints a message and returns `NO_API_KEY`."""

    monkeypatch.delenv("BUNNY_API_KEY", raising=False)

    args = [
        "preview",
        "cariad.engineering",
    ]

    return_code = main(args)

    captured = capsys.readouterr()

    expected = f"No API key at {yellow('BUNNY_API_KEY')}.\n"

    assert captured.err == expected
    assert return_code == ReturnCode.NO_API_KEY


def test_step_failed_returns_problem_exit_code(
    mock_handle: Mock,
    monkeypatch: MonkeyPatch,
    problem: Problem,
) -> None:
    """Test that a failed step returns its problem's exit code."""

    monkeypatch.setenv("BUNNY_API_KEY", "test-api-key")
    mock_handle.side_effect = StepFailed(problem)

    args = [
        "preview",
        "cariad.engineering",
    ]

    return_code = main(args)

    assert return_code == ReturnCode.NO_DNS_ZONE
