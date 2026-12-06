from ansiscape import bright_green, yellow
from pytest import mark, param

from hutch.change import Change
from hutch.step import Step


@mark.parametrize(
    ("change", "word"),
    [
        param(Change.CREATE, "CREATED", id="create"),
        param(Change.REMOVE, "REMOVED", id="remove"),
        param(Change.UPDATE, "UPDATED", id="update"),
    ],
)
def test_outcome__changed(change: Change, word: str) -> None:
    """Test that `outcome` is the change the step made when deploying."""

    step = Step(deploy=True)
    step.should(change)
    expected = str(bright_green(word))

    assert step.outcome == expected


def test_outcome__latest_change() -> None:
    """Test that `outcome` is the change the step noted last."""

    step = Step(deploy=True)
    step.should(Change.CREATE)
    step.should(Change.UPDATE)
    expected = str(bright_green("UPDATED"))

    assert step.outcome == expected


@mark.parametrize(
    "deploy",
    [
        param(True, id="deploy"),
        param(False, id="preview"),
    ],
)
def test_outcome__ok(deploy: bool) -> None:
    """Test that `outcome` is "OK" when the step needs no change."""

    step = Step(deploy=deploy)
    expected = str(bright_green("OK"))

    assert step.outcome == expected


@mark.parametrize(
    ("change", "words"),
    [
        param(Change.CREATE, "WOULD CREATE", id="create"),
        param(Change.REMOVE, "WOULD REMOVE", id="remove"),
        param(Change.UPDATE, "WOULD UPDATE", id="update"),
    ],
)
def test_outcome__previewed(change: Change, words: str) -> None:
    """Test that `outcome` is the change the step would make when previewing."""

    step = Step(deploy=False)
    step.should(change)
    expected = str(yellow(words))

    assert step.outcome == expected
