from unittest.mock import Mock

from pytest import CaptureFixture, MonkeyPatch, mark, param

from hutch.confirmation import confirm


def test_confirm(
    capsys: CaptureFixture[str],
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `confirm` asks on stderr and confirms when the user types "yes"."""

    monkeypatch.setattr("builtins.input", Mock(return_value="yes"))

    confirmed = confirm()
    captured = capsys.readouterr()

    assert captured.err == 'Type "yes" to deploy these changes: '
    assert captured.out == ""
    assert confirmed is True


@mark.parametrize(
    "answer",
    [
        param("", id="empty"),
        param("no", id="no"),
        param("y", id="shortened"),
        param("YES", id="upper case"),
        param("yes please", id="yes and more"),
    ],
)
def test_confirm__any_other_answer(
    answer: str,
    capsys: CaptureFixture[str],
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `confirm` declines when the user types anything but "yes"."""

    monkeypatch.setattr("builtins.input", Mock(return_value=answer))

    confirmed = confirm()
    captured = capsys.readouterr()

    assert captured.err == 'Type "yes" to deploy these changes: '
    assert captured.out == ""
    assert confirmed is False


def test_confirm__end_of_file(
    capsys: CaptureFixture[str],
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `confirm` declines and ends the question's line when stdin ends."""

    monkeypatch.setattr("builtins.input", Mock(side_effect=EOFError))

    confirmed = confirm()
    captured = capsys.readouterr()

    assert captured.err == 'Type "yes" to deploy these changes: \n'
    assert captured.out == ""
    assert confirmed is False


def test_confirm__interrupted(
    capsys: CaptureFixture[str],
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `confirm` declines and ends the question's line when the user interrupts."""

    monkeypatch.setattr("builtins.input", Mock(side_effect=KeyboardInterrupt))

    confirmed = confirm()
    captured = capsys.readouterr()

    assert captured.err == 'Type "yes" to deploy these changes: \n'
    assert captured.out == ""
    assert confirmed is False


@mark.parametrize(
    "answer",
    [
        param(" yes", id="leading space"),
        param("\tyes\t", id="tabs"),
        param("yes ", id="trailing space"),
    ],
)
def test_confirm__surrounding_whitespace(
    answer: str,
    monkeypatch: MonkeyPatch,
) -> None:
    """Test that `confirm` confirms when there's whitespace around the user's "yes"."""

    monkeypatch.setattr("builtins.input", Mock(return_value=answer))

    confirmed = confirm()

    assert confirmed is True
