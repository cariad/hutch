from ansiscape import yellow
from pytest import CaptureFixture

from hutch.caching import CachingSurvey, print_extensions


def test_print_extensions(capsys: CaptureFixture[str]) -> None:
    """Test that `print_extensions` lists the extensions by how long they're cached."""

    survey = CachingSurvey(
        immutable=("css", "webp"),
        mutable=("html",),
        unaccounted={},
    )

    print_extensions(survey)
    captured = capsys.readouterr()

    expected = (
        f"Immutable: {yellow('css')} and {yellow('webp')}\n"
        f"5-minute cache: {yellow('html')}\n"
    )

    assert captured.err == ""
    assert captured.out == expected


def test_print_extensions__none(capsys: CaptureFixture[str]) -> None:
    """Test that `print_extensions` says when there are no extensions."""

    survey = CachingSurvey(
        immutable=(),
        mutable=(),
        unaccounted={},
    )

    print_extensions(survey)
    captured = capsys.readouterr()

    expected = "Immutable: none\n5-minute cache: none\n"

    assert captured.out == expected
