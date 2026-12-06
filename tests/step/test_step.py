from ansiscape import bright_green, yellow
from pytest import CaptureFixture, mark, param, raises

from hutch.change import Change
from hutch.step import step


@mark.parametrize(
    ("change", "word"),
    [
        param(Change.CREATE, "CREATED", id="create"),
        param(Change.REMOVE, "REMOVED", id="remove"),
        param(Change.UPDATE, "UPDATED", id="update"),
    ],
)
def test_step__changed(
    capsys: CaptureFixture[str],
    change: Change,
    word: str,
) -> None:
    """Test that `step` prints the change it made after its text when deploying."""

    with step("Checking cariad.engineering...", deploy=True) as current:
        should = current.should(change)

    captured = capsys.readouterr()
    expected = f"Checking cariad.engineering... {bright_green(word)}\n"

    assert captured.err == expected
    assert captured.out == ""
    assert should is True


def test_step__default(capsys: CaptureFixture[str]) -> None:
    """Test that `step` makes its change unless it's told to preview."""

    with step("Checking cariad.engineering...") as current:
        should = current.should(Change.CREATE)

    captured = capsys.readouterr()
    expected = f"Checking cariad.engineering... {bright_green('CREATED')}\n"

    assert captured.err == expected
    assert should is True


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_step__fail(
    capsys: CaptureFixture[str],
    deploy: bool,
) -> None:
    """Test that `step` doesn't print an outcome when the step raises an exception."""

    with (
        raises(ValueError),
        step("Checking cariad.engineering...", deploy=deploy) as current,
    ):
        current.should(Change.CREATE)
        raise ValueError

    captured = capsys.readouterr()

    assert captured.err == "Checking cariad.engineering..."
    assert captured.out == ""


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_step__ok(
    capsys: CaptureFixture[str],
    deploy: bool,
) -> None:
    """Test that `step` prints "OK" after its text when nothing needs to change."""

    with step("Checking cariad.engineering...", deploy=deploy):
        pass

    captured = capsys.readouterr()
    expected = f"Checking cariad.engineering... {bright_green('OK')}\n"

    assert captured.err == expected
    assert captured.out == ""


@mark.parametrize(
    ("change", "words"),
    [
        param(Change.CREATE, "WOULD CREATE", id="create"),
        param(Change.REMOVE, "WOULD REMOVE", id="remove"),
        param(Change.UPDATE, "WOULD UPDATE", id="update"),
    ],
)
def test_step__previewed(
    capsys: CaptureFixture[str],
    change: Change,
    words: str,
) -> None:
    """Test that `step` prints the change it would make after its text when previewing."""

    with step("Checking cariad.engineering...", deploy=False) as current:
        should = current.should(change)

    captured = capsys.readouterr()
    expected = f"Checking cariad.engineering... {yellow(words)}\n"

    assert captured.err == expected
    assert captured.out == ""
    assert should is False
