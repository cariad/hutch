from hutch.website import Website


def test_hostnames(website: Website) -> None:
    """Test that `hostnames` gives the domain, then the domain that redirects to it."""

    expected = (
        "cariad.engineering",
        "www.cariad.engineering",
    )

    assert website.hostnames == expected


def test_hostnames__www(website_www: Website) -> None:
    """Test that `hostnames` gives a `www` domain first when the website is served there."""

    expected = (
        "www.cariad.engineering",
        "cariad.engineering",
    )

    assert website_www.hostnames == expected
