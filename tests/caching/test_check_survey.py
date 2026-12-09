from pathlib import Path

from pytest import CaptureFixture, raises

from hutch.caching import CachingSurvey, check_survey
from hutch.exceptions import CachingNotAccountedFor
from hutch.return_code import ReturnCode


def test_check_survey(capsys: CaptureFixture[str]) -> None:
    """Test that `check_survey` passes silently when no files are unaccounted for."""

    survey = CachingSurvey(
        immutable=("css",),
        mutable=("html",),
        unaccounted={},
    )

    check_survey(survey, Path("build"), Path("hutch.json"))
    captured = capsys.readouterr()

    assert captured.err == ""
    assert captured.out == ""


def test_check_survey__unaccounted(capsys: CaptureFixture[str]) -> None:
    """Test that `check_survey` prints only the problem, then raises."""

    survey = CachingSurvey(
        immutable=("css",),
        mutable=("html", "png"),
        unaccounted={
            "png": (Path("image.png"),),
        },
    )

    with raises(CachingNotAccountedFor) as ex:
        check_survey(survey, Path("build"), Path("hutch.json"))

    captured = capsys.readouterr()
    problems = captured.err.count("PROBLEM:")

    assert captured.out == ""
    assert ex.value.problem.exit_code == ReturnCode.CACHING_NOT_ACCOUNTED_FOR
    assert problems == 1
