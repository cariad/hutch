from pytest import mark, param

from hutch.dns_records import CnameRecordPlan, plan_cname_record
from hutch.models import DnsRecord
from tests.models import make_dns_record


def test_plan_cname_record() -> None:
    """Test that `plan_cname_record` creates the record when the DNS zone has none."""

    plan = plan_cname_record(
        [],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(),
    )

    assert plan == expected


def test_plan_cname_record__a_and_aaaa_replaced() -> None:
    """Test that `plan_cname_record` replaces A and AAAA records with the same name."""

    a = make_dns_record(12, "www", "192.0.2.1", record_type=0)
    aaaa = make_dns_record(13, "www", "2001:db8::1", record_type=1)

    plan = plan_cname_record(
        [aaaa, a],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(a, aaaa),
    )

    assert plan == expected


def test_plan_cname_record__accelerated_replaced() -> None:
    """Test that `plan_cname_record` replaces an accelerated CNAME record."""

    accelerated = make_dns_record(
        12,
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
        accelerated=True,
    )

    plan = plan_cname_record(
        [accelerated],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(accelerated,),
    )

    assert plan == expected


def test_plan_cname_record__disabled_replaced() -> None:
    """Test that `plan_cname_record` replaces a disabled CNAME record."""

    disabled = make_dns_record(
        12,
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
        disabled=True,
    )

    plan = plan_cname_record(
        [disabled],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(disabled,),
    )

    assert plan == expected


def test_plan_cname_record__duplicates() -> None:
    """Test that `plan_cname_record` keeps only the oldest copy of the right record."""

    newer = make_dns_record(13, "www", "cariad-engineering-20261205123456.b-cdn.net")
    newest = make_dns_record(14, "www", "cariad-engineering-20261205123456.b-cdn.net")
    oldest = make_dns_record(12, "www", "cariad-engineering-20261205123456.b-cdn.net")

    plan = plan_cname_record(
        [newest, oldest, newer],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=False,
        remove=(newer, newest),
    )

    assert plan == expected


@mark.parametrize(
    ("record_name", "record_value", "name", "target"),
    [
        param(
            "WWW",
            "Cariad-Engineering-20261205123456.B-CDN.net",
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
            id="letter case of the record",
        ),
        param(
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
            "WWW",
            "Cariad-Engineering-20261205123456.B-CDN.net",
            id="letter case of the request",
        ),
        param(
            "www.",
            "cariad-engineering-20261205123456.b-cdn.net.",
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
            id="trailing dot of the record",
        ),
        param(
            "www",
            "cariad-engineering-20261205123456.b-cdn.net",
            "www.",
            "cariad-engineering-20261205123456.b-cdn.net.",
            id="trailing dot of the request",
        ),
    ],
)
def test_plan_cname_record__letter_case_and_trailing_dot(
    name: str,
    record_name: str,
    record_value: str,
    target: str,
) -> None:
    """Test that `plan_cname_record` ignores letter case and trailing dots."""

    record = make_dns_record(12, record_name, record_value)

    plan = plan_cname_record([record], name, target)

    expected = CnameRecordPlan(
        create=False,
        remove=(),
    )

    assert plan == expected


def test_plan_cname_record__no_target() -> None:
    """Test that `plan_cname_record` creates the record when there's no target yet."""

    plan = plan_cname_record([], "www", None)

    expected = CnameRecordPlan(
        create=True,
        remove=(),
    )

    assert plan == expected


def test_plan_cname_record__no_target__other_names_and_types() -> None:
    """Test that `plan_cname_record` leaves other records alone if there's no target."""

    records = [
        make_dns_record(11, "", "example.com"),
        make_dns_record(12, "www", "v=spf1 -all", record_type=3),
        make_dns_record(13, "blog", "192.0.2.1", record_type=0),
    ]

    plan = plan_cname_record(records, "www", None)

    expected = CnameRecordPlan(
        create=True,
        remove=(),
    )

    assert plan == expected


def test_plan_cname_record__no_target__records_replaced() -> None:
    """
    Test that `plan_cname_record` replaces the name's records if there's no target.

    Every A, AAAA and CNAME record with the name is replaced.
    """

    a = make_dns_record(12, "www", "192.0.2.1", record_type=0)
    aaaa = make_dns_record(13, "www", "2001:db8::1", record_type=1)
    cname = make_dns_record(14, "www", "cariad-engineering-20261205123456.b-cdn.net")
    no_value = make_dns_record(15, "www", None)

    plan = plan_cname_record([no_value, cname, aaaa, a], "www", None)

    expected = CnameRecordPlan(
        create=True,
        remove=(a, aaaa, cname, no_value),
    )

    assert plan == expected


def test_plan_cname_record__none_name() -> None:
    """Test that `plan_cname_record` treats an unnamed record as the domain's own."""

    apex = make_dns_record(11, None, "cariad-engineering-20261205123456.b-cdn.net")

    plan = plan_cname_record(
        [apex],
        "",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=False,
        remove=(),
    )

    assert plan == expected


def test_plan_cname_record__none_value() -> None:
    """Test that `plan_cname_record` replaces a CNAME record with no value."""

    empty = make_dns_record(12, "www", None)

    plan = plan_cname_record(
        [empty],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(empty,),
    )

    assert plan == expected


def test_plan_cname_record__other_names() -> None:
    """Test that `plan_cname_record` leaves records with other names alone."""

    records = [
        make_dns_record(11, "", "example.com"),
        make_dns_record(13, "blog", "192.0.2.1", record_type=0),
        make_dns_record(14, "www.blog", "example.com"),
    ]

    plan = plan_cname_record(
        records,
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(),
    )

    assert plan == expected


@mark.parametrize(
    "record_type",
    [
        param(3, id="TXT"),
        param(4, id="MX"),
        param(12, id="NS"),
    ],
)
def test_plan_cname_record__other_types(record_type: int) -> None:
    """Test that `plan_cname_record` leaves other types of record alone."""

    other = make_dns_record(12, "www", "example.com", record_type=record_type)

    plan = plan_cname_record(
        [other],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(),
    )

    assert plan == expected


@mark.parametrize(
    "name",
    [
        param("", id="domain"),
        param("www", id="subdomain"),
    ],
)
def test_plan_cname_record__right_record(
    dns_records: list[DnsRecord],
    name: str,
) -> None:
    """Test that `plan_cname_record` changes nothing when the right record is there."""

    plan = plan_cname_record(
        dns_records,
        name,
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=False,
        remove=(),
    )

    assert plan == expected


def test_plan_cname_record__wrong_target() -> None:
    """Test that `plan_cname_record` replaces a CNAME record that points elsewhere."""

    wrong = make_dns_record(12, "www", "example.com")

    plan = plan_cname_record(
        [wrong],
        "www",
        "cariad-engineering-20261205123456.b-cdn.net",
    )

    expected = CnameRecordPlan(
        create=True,
        remove=(wrong,),
    )

    assert plan == expected
