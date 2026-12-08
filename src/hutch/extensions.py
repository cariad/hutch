from re import fullmatch


def is_extension(value: str) -> bool:
    """
    Check whether a value can be a filename extension in Hutch's configuration.

    Args:
        value: Value.

    Returns:
        Whether the value is only lowercase letters and digits.
    """

    return fullmatch(r"[0-9a-z]+", value) is not None
