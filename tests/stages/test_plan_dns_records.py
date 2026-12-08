from unittest.mock import Mock, call

from pytest import raises

from hutch.change import Change
from hutch.models import DnsRecord, PullZone
from hutch.resources import Resources
from hutch.stages import plan_dns_records
from hutch.website import Website
from tests.models import make_dns_record
from tests.plans import apply_plan, describe_plan


def test_plan_dns_records(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` plans nothing when both domains are right.

    Both domains already point at the pull zone.
    """

    plan = plan_dns_records(website, pull_zone, dns_records)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    assert described == []
    assert mock_bunny.method_calls == []


def test_plan_dns_records__accelerated(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` replaces an accelerated CNAME record.

    It's replaced with an unaccelerated one.
    """

    records = [
        make_dns_record(
            11,
            "",
            "cariad-engineering-20261205123456.b-cdn.net",
            accelerated=True,
        ),
        dns_records[1],
    ]

    plan = plan_dns_records(website, pull_zone, records)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected_calls = [
        call.delete_dns_record(1, 11),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
    ]

    expected_plan = [
        (
            Change.REMOVE,
            (
                "Remove CNAME record cariad-engineering-20261205123456.b-cdn.net "
                "from cariad.engineering"
            ),
        ),
        (Change.CREATE, "Point cariad.engineering at the pull zone"),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls


def test_plan_dns_records__conflicts(
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` removes conflicting records first.

    Each domain's conflicting records are removed before its CNAME record is created.
    """

    records = [
        make_dns_record(24, "www", "example.com"),
        make_dns_record(23, "", "v=spf1 -all", record_type=3),
        make_dns_record(22, "", "2001:db8::1", record_type=1),
        make_dns_record(21, "", "1.2.3.4", record_type=0),
        make_dns_record(25, "blog", "5.6.7.8", record_type=0),
        make_dns_record(26, None, "9.10.11.12", record_type=0),
    ]

    plan = plan_dns_records(website, pull_zone, records)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected_calls = [
        call.delete_dns_record(1, 21),
        call.delete_dns_record(1, 22),
        call.delete_dns_record(1, 26),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.delete_dns_record(1, 24),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
    ]

    expected_plan = [
        (Change.REMOVE, "Remove A record 1.2.3.4 from cariad.engineering"),
        (Change.REMOVE, "Remove AAAA record 2001:db8::1 from cariad.engineering"),
        (Change.REMOVE, "Remove A record 9.10.11.12 from cariad.engineering"),
        (Change.CREATE, "Point cariad.engineering at the pull zone"),
        (
            Change.REMOVE,
            "Remove CNAME record example.com from www.cariad.engineering",
        ),
        (Change.CREATE, "Point www.cariad.engineering at the pull zone"),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls


def test_plan_dns_records__copy(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` removes a duplicate CNAME record.

    No other CNAME record is created.
    """

    records = [
        make_dns_record(13, "", "Cariad-Engineering-20261205123456.b-cdn.net."),
        *dns_records,
    ]

    plan = plan_dns_records(website, pull_zone, records)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected_calls = [
        call.delete_dns_record(1, 13),
    ]

    expected_plan = [
        (
            Change.REMOVE,
            (
                "Remove CNAME record Cariad-Engineering-20261205123456.b-cdn.net. "
                "from cariad.engineering"
            ),
        ),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls


def test_plan_dns_records__new(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """Test that `plan_dns_records` points both domains at a new pull zone."""

    plan = plan_dns_records(website, new_pull_zone, [])

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected_calls = [
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
    ]

    expected_plan = [
        (Change.CREATE, "Point cariad.engineering at the pull zone"),
        (Change.CREATE, "Point www.cariad.engineering at the pull zone"),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls


def test_plan_dns_records__no_pull_zone(
    missing_resources: Resources,
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` points both domains at a new pull zone.

    The pull zone exists by the time the records are created.
    """

    plan = plan_dns_records(website, None, [])

    described = describe_plan(plan)

    missing_resources.pull_zone = new_pull_zone.model_copy(
        update={
            "Name": "cariad-engineering-20261206000000",
        },
    )

    apply_plan(plan, mock_bunny, missing_resources)

    expected_calls = [
        call.create_cname_record(1, "", "cariad-engineering-20261206000000.b-cdn.net"),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261206000000.b-cdn.net",
        ),
    ]

    expected_plan = [
        (Change.CREATE, "Point cariad.engineering at the pull zone"),
        (Change.CREATE, "Point www.cariad.engineering at the pull zone"),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls


def test_plan_dns_records__no_pull_zone__not_created(
    missing_resources: Resources,
    mock_bunny: Mock,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` plans changes that fail without a pull zone.

    They fail without calling bunny.net when the pull zone still doesn't exist.
    """

    plan = plan_dns_records(website, None, [])

    with raises(RuntimeError) as ex:
        apply_plan(plan, mock_bunny, missing_resources)

    assert mock_bunny.method_calls == []
    assert str(ex.value) == "The pull zone hasn't been created yet"


def test_plan_dns_records__no_pull_zone__records(
    dns_records: list[DnsRecord],
    missing_resources: Resources,
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` removes both domains' records with no pull zone.

    Every A, AAAA and CNAME record is removed from both domains.
    """

    records = [
        *dns_records,
        make_dns_record(21, "", "1.2.3.4", record_type=0),
        make_dns_record(22, "www", "2001:db8::1", record_type=1),
        make_dns_record(23, "", "v=spf1 -all", record_type=3),
        make_dns_record(24, "www", "example.com"),
        make_dns_record(25, "blog", "5.6.7.8", record_type=0),
    ]

    plan = plan_dns_records(website, None, records)

    described = describe_plan(plan)

    missing_resources.pull_zone = new_pull_zone
    apply_plan(plan, mock_bunny, missing_resources)

    expected_calls = [
        call.delete_dns_record(1, 11),
        call.delete_dns_record(1, 21),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
        call.delete_dns_record(1, 12),
        call.delete_dns_record(1, 22),
        call.delete_dns_record(1, 24),
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
    ]

    expected_plan = [
        (
            Change.REMOVE,
            (
                "Remove CNAME record cariad-engineering-20261205123456.b-cdn.net "
                "from cariad.engineering"
            ),
        ),
        (Change.REMOVE, "Remove A record 1.2.3.4 from cariad.engineering"),
        (Change.CREATE, "Point cariad.engineering at the pull zone"),
        (
            Change.REMOVE,
            (
                "Remove CNAME record cariad-engineering-20261205123456.b-cdn.net "
                "from www.cariad.engineering"
            ),
        ),
        (
            Change.REMOVE,
            "Remove AAAA record 2001:db8::1 from www.cariad.engineering",
        ),
        (
            Change.REMOVE,
            "Remove CNAME record example.com from www.cariad.engineering",
        ),
        (Change.CREATE, "Point www.cariad.engineering at the pull zone"),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls


def test_plan_dns_records__no_value(
    dns_records: list[DnsRecord],
    mock_bunny: Mock,
    pull_zone: PullZone,
    resources: Resources,
    website: Website,
) -> None:
    """
    Test that `plan_dns_records` removes a CNAME record that has no value.

    The value is left out of the change's text.
    """

    records = [
        *dns_records,
        make_dns_record(13, "www", None),
    ]

    plan = plan_dns_records(website, pull_zone, records)

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected_calls = [
        call.delete_dns_record(1, 13),
    ]

    expected_plan = [
        (Change.REMOVE, "Remove CNAME record from www.cariad.engineering"),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls


def test_plan_dns_records__www(
    mock_bunny: Mock,
    new_pull_zone: PullZone,
    resources: Resources,
    website_www: Website,
) -> None:
    """
    Test that `plan_dns_records` points a `www` website's domain first.

    Its redirecting domain is pointed after it.
    """

    plan = plan_dns_records(website_www, new_pull_zone, [])

    described = describe_plan(plan)
    apply_plan(plan, mock_bunny, resources)

    expected_calls = [
        call.create_cname_record(
            1,
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
        ),
        call.create_cname_record(1, "", "cariad-engineering-20261205123456.b-cdn.net"),
    ]

    expected_plan = [
        (Change.CREATE, "Point www.cariad.engineering at the pull zone"),
        (Change.CREATE, "Point cariad.engineering at the pull zone"),
    ]

    assert described == expected_plan
    assert mock_bunny.method_calls == expected_calls
