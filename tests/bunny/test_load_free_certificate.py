from unittest.mock import Mock

from friendrequest import FriendRequest

from hutch.bunny import Bunny


def test_load_free_certificate(
    bunny: Bunny,
    requests: FriendRequest,
) -> None:
    """Test that `load_free_certificate` requests a normalised hostname's certificate."""

    requests.expect.get(
        "/pullzone/loadFreeCertificate",
        params={
            "hostname": "cariad.engineering",
        },
    )

    bunny.load_free_certificate("Cariad.Engineering.")


def test_load_free_certificate__timeout(
    bunny: Bunny,
    mock_request: Mock,
) -> None:
    """Test that `load_free_certificate` waits 30 seconds for a response."""

    bunny.load_free_certificate("cariad.engineering")

    assert mock_request.call_args.kwargs["timeout"] == 30
