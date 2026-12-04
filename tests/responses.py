from io import BytesIO

from requests import Response


def make_response(
    status: int,
    body: str = "",
) -> Response:
    """
    Make a response.

    Args:
        status: HTTP status code.
        body: Body.

    Returns:
        Response.
    """

    response = Response()

    response.raw = BytesIO(body.encode())
    response.status_code = status
    response.url = "https://api.bunny.net/foo"

    return response
