from pytest import mark, param

from hutch.change import Change
from hutch.step import Step


@mark.parametrize(
    "change",
    [
        param(Change.CREATE, id="create"),
        param(Change.REMOVE, id="remove"),
        param(Change.UPDATE, id="update"),
    ],
)
def test_should__deploy(change: Change) -> None:
    """Test that `should` says to make a change when deploying."""

    step = Step(deploy=True)

    assert step.should(change) is True


@mark.parametrize(
    "change",
    [
        param(Change.CREATE, id="create"),
        param(Change.REMOVE, id="remove"),
        param(Change.UPDATE, id="update"),
    ],
)
def test_should__preview(change: Change) -> None:
    """Test that `should` says not to make a change when previewing."""

    step = Step(deploy=False)

    assert step.should(change) is False
