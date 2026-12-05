from pydantic import ValidationError

from hutch.models import DnsZone


def make_validation_error() -> ValidationError:
    """
    Make the validation error raised by fitting an empty body to `DnsZone`.

    Returns:
        Validation error.
    """

    try:
        DnsZone.model_validate({})

    except ValidationError as ex:
        return ex

    raise AssertionError("Validation unexpectedly passed")
