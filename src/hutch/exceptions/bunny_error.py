from typing import Any

from pydantic import ValidationError
from requests import JSONDecodeError, Response


class BunnyError(Exception):
    """Raised when the bunny.net API fails or does something unexpected."""

    def __init__(
        self,
        cause: Exception | None = None,
        message: str | None = None,
        response: Response | None = None,
    ) -> None:
        """
        Initialise the exception.

        Args:
            cause: Exception that made the response unusable, if any.
            message: Description of what went wrong, to use instead of describing
                the response.
            response: bunny.net's response, if any.
        """

        self._cause = cause
        """Exception that made the response unusable, if any."""

        self._message = message
        """Description of what went wrong, if given."""

        self._response = response
        """bunny.net's response, if any."""

        super().__init__(self._make_message(cause, message, response))

    def __reduce__(
        self,
    ) -> tuple[
        type[BunnyError],
        tuple[Exception | None, str | None, Response | None],
        dict[str, Any],
    ]:
        """
        Describe how to pickle the exception.

        Returns:
            Class, its initialisation arguments, and state to restore.
        """

        return (
            self.__class__,
            (self._cause, self._message, self._response),
            self.__dict__,
        )

    @staticmethod
    def _make_message(
        cause: Exception | None,
        message: str | None,
        response: Response | None,
    ) -> str:
        """
        Describe what went wrong.

        Args:
            cause: Exception that made the response unusable, if any.
            message: Description of what went wrong, if given.
            response: bunny.net's response, or `None` if there wasn't one.

        Returns:
            Description of what went wrong.
        """

        if message is not None:
            if cause is None:
                return message

            return f"{message}: {cause}"

        if response is None:
            if cause is None:
                return "Couldn't communicate with bunny.net"

            return f"Couldn't communicate with bunny.net: {cause}"

        if 300 <= response.status_code < 400:
            return (
                f"Refusing to follow HTTP {response.status_code} redirect from "
                f"{response.url}"
            )

        if response.status_code >= 400:
            return (
                f"bunny.net responded HTTP {response.status_code} to {response.url} "
                f"({response.text or 'no explanation'})"
            )

        if isinstance(cause, JSONDecodeError):
            return (
                f"bunny.net responded to {response.url} with a body that isn't "
                f"JSON: {cause}"
            )

        if isinstance(cause, ValidationError):
            return (
                f"bunny.net responded to {response.url} with a body that doesn't "
                f"fit {cause.title}: {cause}"
            )

        if cause is None:
            return f"bunny.net responded unexpectedly to {response.url}"

        return f"bunny.net responded unexpectedly to {response.url}: {cause}"

    @property
    def error_key(self) -> str | None:
        """bunny.net's key for what went wrong, if the response has one."""

        if self._response is None:
            return None

        try:
            body = self._response.json()

        except JSONDecodeError:
            return None

        if not isinstance(body, dict):
            return None

        key = body.get("ErrorKey")
        return key if isinstance(key, str) else None

    @property
    def response(self) -> Response | None:
        """bunny.net's response, if any."""

        return self._response
