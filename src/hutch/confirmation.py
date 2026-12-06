import sys

CONFIRMATION = "yes"
"""What the user must type to deploy planned changes."""


def confirm() -> bool:
    """
    Ask the user to confirm that the planned changes should be deployed.

    The question is printed to stderr, and the answer is read from stdin. Only
    "yes" confirms. Any other answer, no answer at all, and an interruption
    all decline.

    Returns:
        `True` if the user confirmed, otherwise `False`.
    """

    print(
        f'Type "{CONFIRMATION}" to deploy these changes: ',
        end="",
        file=sys.stderr,
        flush=True,
    )

    try:
        answer = input()

    except EOFError, KeyboardInterrupt:
        # End the question's line, since the user didn't.
        print(file=sys.stderr)
        return False

    return answer.strip() == CONFIRMATION
