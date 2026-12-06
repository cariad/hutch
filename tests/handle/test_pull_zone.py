from unittest.mock import Mock, call

from hutch.handle import handle
from hutch.models import DnsZone, PullZone, StorageZone
from hutch.request import Request


def test_handle__deploy_new_pull_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy: Request,
) -> None:
    """Test that `handle` deploys a new storage zone and pull zone for the domain."""

    mock_bunny.create_pull_zone.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="cariadengineering-20261205123456",
    )

    mock_bunny.create_storage_zone_for_domain.return_value = StorageZone(
        Id=123,
        Name="cariad-engineering",
    )

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

    expected = [
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.get_pull_zone_by_domain("cariad.engineering"),
        call.create_storage_zone_for_domain("cariad.engineering"),
        call.create_pull_zone("cariad.engineering", 123),
        call.create_cname_record(1, "", "cariadengineering-20261205123456.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariadengineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.enforce_ssl(456, "cariad.engineering"),
        call.redirect_hostname(
            456,
            "www.cariad.engineering",
            "cariad.engineering",
            except_acme_challenges=True,
        ),
        call.redirect_hostname(
            456,
            "cariadengineering-20261205123456.b-cdn.net",
            "cariad.engineering",
        ),
        call.set_content_type(456, "webmanifest", "application/manifest+json"),
        call.cache_for_one_year(456, "css"),
        call.cache_for_one_year(456, "webp"),
        call.cache_for_one_year(456, "woff2"),
    ]

    assert mock_bunny.method_calls == expected


def test_handle__deploy_new_pull_zone__subdomain(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy_subdomain: Request,
) -> None:
    """Test that `handle` deploys a subdomain in its parent's DNS zone, with a `www` redirect."""

    mock_bunny.create_pull_zone.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="blogcariadengineering-20261205123456",
    )

    mock_bunny.create_storage_zone_for_domain.return_value = StorageZone(
        Id=123,
        Name="blog-cariad-engineering",
    )

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_subdomain)

    expected = [
        call.get_dns_zone_by_domain("blog.cariad.engineering"),
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.get_pull_zone_by_domain("blog.cariad.engineering"),
        call.create_storage_zone_for_domain("blog.cariad.engineering"),
        call.create_pull_zone("blog.cariad.engineering", 123),
        call.create_cname_record(
            1,
            "blog",
            "blogcariadengineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(
            1,
            "www.blog",
            "blogcariadengineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "blog.cariad.engineering"),
        call.load_free_certificate("blog.cariad.engineering"),
        call.add_pull_zone_hostname(456, "www.blog.cariad.engineering"),
        call.load_free_certificate("www.blog.cariad.engineering"),
        call.enforce_ssl(456, "blog.cariad.engineering"),
        call.redirect_hostname(
            456,
            "www.blog.cariad.engineering",
            "blog.cariad.engineering",
            except_acme_challenges=True,
        ),
        call.redirect_hostname(
            456,
            "blogcariadengineering-20261205123456.b-cdn.net",
            "blog.cariad.engineering",
        ),
        call.set_content_type(456, "webmanifest", "application/manifest+json"),
        call.cache_for_one_year(456, "css"),
        call.cache_for_one_year(456, "webp"),
        call.cache_for_one_year(456, "woff2"),
    ]

    assert mock_bunny.method_calls == expected
    mock_get_nameservers.assert_called_once_with("cariad.engineering")


def test_handle__deploy_new_pull_zone__subdomain_dns_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy_subdomain: Request,
) -> None:
    """Test that `handle` deploys a subdomain at the apex of its own DNS zone."""

    mock_bunny.create_pull_zone.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="blogcariadengineering-20261205123456",
    )

    mock_bunny.create_storage_zone_for_domain.return_value = StorageZone(
        Id=123,
        Name="storage",
    )

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        DnsZone(
            Domain="blog.cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_subdomain)

    expected_cname_records = [
        call(1, "", "blogcariadengineering-20261205123456.b-cdn.net"),
        call(1, "www", "blogcariadengineering-20261205123456.b-cdn.net"),
    ]

    expected_redirects = [
        call(
            456,
            "www.blog.cariad.engineering",
            "blog.cariad.engineering",
            except_acme_challenges=True,
        ),
        call(
            456,
            "blogcariadengineering-20261205123456.b-cdn.net",
            "blog.cariad.engineering",
        ),
    ]

    assert mock_bunny.create_cname_record.call_args_list == expected_cname_records
    assert mock_bunny.redirect_hostname.call_args_list == expected_redirects


def test_handle__deploy_new_pull_zone__www(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy_www: Request,
) -> None:
    """Test that `handle` deploys a `www` domain, redirecting the apex domain to it."""

    mock_bunny.create_pull_zone.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="wwwcariadengineering-20261205123456",
    )

    mock_bunny.create_storage_zone_for_domain.return_value = StorageZone(
        Id=123,
        Name="www-cariad-engineering",
    )

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_www)

    expected = [
        call.get_dns_zone_by_domain("www.cariad.engineering"),
        call.get_dns_zone_by_domain("cariad.engineering"),
        call.get_pull_zone_by_domain("www.cariad.engineering"),
        call.create_storage_zone_for_domain("www.cariad.engineering"),
        call.create_pull_zone("www.cariad.engineering", 123),
        call.create_cname_record(
            1,
            "www",
            "wwwcariadengineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(
            1,
            "",
            "wwwcariadengineering-20261205123456.b-cdn.net",
        ),
        call.add_pull_zone_hostname(456, "www.cariad.engineering"),
        call.load_free_certificate("www.cariad.engineering"),
        call.add_pull_zone_hostname(456, "cariad.engineering"),
        call.load_free_certificate("cariad.engineering"),
        call.enforce_ssl(456, "www.cariad.engineering"),
        call.redirect_hostname(
            456,
            "cariad.engineering",
            "www.cariad.engineering",
            except_acme_challenges=True,
        ),
        call.redirect_hostname(
            456,
            "wwwcariadengineering-20261205123456.b-cdn.net",
            "www.cariad.engineering",
        ),
        call.set_content_type(456, "webmanifest", "application/manifest+json"),
        call.cache_for_one_year(456, "css"),
        call.cache_for_one_year(456, "webp"),
        call.cache_for_one_year(456, "woff2"),
    ]

    assert mock_bunny.method_calls == expected
    mock_get_nameservers.assert_called_once_with("cariad.engineering")


def test_handle__deploy_new_pull_zone__www_subdomain(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy_www_subdomain: Request,
) -> None:
    """Test that `handle` deploys a `www` subdomain of a subdomain, redirecting the subdomain to it."""

    mock_bunny.create_pull_zone.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="wwwblogcariadengineering-20261205123456",
    )

    mock_bunny.create_storage_zone_for_domain.return_value = StorageZone(
        Id=123,
        Name="storage",
    )

    mock_bunny.get_dns_zone_by_domain.side_effect = [
        None,
        None,
        DnsZone(
            Domain="cariad.engineering",
            Id=1,
            Nameserver1="kiki.bunny.net",
            Nameserver2="coco.bunny.net",
        ),
    ]

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy_www_subdomain)

    expected_cname_records = [
        call(1, "www.blog", "wwwblogcariadengineering-20261205123456.b-cdn.net"),
        call(1, "blog", "wwwblogcariadengineering-20261205123456.b-cdn.net"),
    ]

    expected_redirects = [
        call(
            456,
            "blog.cariad.engineering",
            "www.blog.cariad.engineering",
            except_acme_challenges=True,
        ),
        call(
            456,
            "wwwblogcariadengineering-20261205123456.b-cdn.net",
            "www.blog.cariad.engineering",
        ),
    ]

    assert mock_bunny.create_cname_record.call_args_list == expected_cname_records
    assert mock_bunny.redirect_hostname.call_args_list == expected_redirects


def test_handle__existing_pull_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_deploy: Request,
) -> None:
    """Test that `handle` doesn't create zones when the domain has a pull zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone_by_domain.return_value = PullZone(
        Hostnames=[],
        Id=456,
        Name="cariad-engineering",
    )

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_deploy)

    mock_bunny.add_pull_zone_hostname.assert_not_called()
    mock_bunny.cache_for_one_year.assert_not_called()
    mock_bunny.create_cname_record.assert_not_called()
    mock_bunny.create_pull_zone.assert_not_called()
    mock_bunny.create_storage_zone_for_domain.assert_not_called()
    mock_bunny.enforce_ssl.assert_not_called()
    mock_bunny.load_free_certificate.assert_not_called()
    mock_bunny.redirect_hostname.assert_not_called()
    mock_bunny.set_content_type.assert_not_called()


def test_handle__preview_new_pull_zone(
    mock_bunny: Mock,
    mock_get_nameservers: Mock,
    mock_load_config: Mock,
    request_preview: Request,
) -> None:
    """Test that `handle` doesn't create zones when previewing a new pull zone."""

    mock_bunny.get_dns_zone_by_domain.return_value = DnsZone(
        Domain="cariad.engineering",
        Id=1,
        Nameserver1="kiki.bunny.net",
        Nameserver2="coco.bunny.net",
    )

    mock_bunny.get_pull_zone_by_domain.return_value = None

    mock_get_nameservers.return_value = ("coco.bunny.net", "kiki.bunny.net")

    handle(mock_bunny, request_preview)

    mock_bunny.add_pull_zone_hostname.assert_not_called()
    mock_bunny.cache_for_one_year.assert_not_called()
    mock_bunny.create_cname_record.assert_not_called()
    mock_bunny.create_pull_zone.assert_not_called()
    mock_bunny.create_storage_zone_for_domain.assert_not_called()
    mock_bunny.enforce_ssl.assert_not_called()
    mock_bunny.load_free_certificate.assert_not_called()
    mock_bunny.redirect_hostname.assert_not_called()
    mock_bunny.set_content_type.assert_not_called()
