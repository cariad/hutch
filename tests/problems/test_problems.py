from pathlib import Path

from pytest import mark, param

from hutch.printing import COLOR, render
from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.problems import (
    caching_not_accounted_for,
    domains_in_different_pull_zones,
    invalid_configuration,
    nameserver_lookup_failed,
    nameservers_not_set,
    no_dns_zone,
    no_dns_zone_nameservers,
    too_many_edge_rules,
)
from hutch.return_code import ReturnCode


@mark.parametrize(
    ("exit_code", "problem", "slug"),
    [
        param(
            ReturnCode.CACHING_NOT_ACCOUNTED_FOR,
            caching_not_accounted_for(
                Path("build"),
                {"png": (Path("cat.png"),)},
                Path("hutch.json"),
            ),
            ProblemSlug.CACHING_NOT_ACCOUNTED_FOR,
            id="caching_not_accounted_for",
        ),
        param(
            ReturnCode.DOMAINS_IN_DIFFERENT_PULL_ZONES,
            domains_in_different_pull_zones(
                "cariad.engineering",
                "www.cariad.engineering",
            ),
            ProblemSlug.DOMAINS_IN_DIFFERENT_PULL_ZONES,
            id="domains_in_different_pull_zones",
        ),
        param(
            ReturnCode.INVALID_CONFIGURATION,
            invalid_configuration(
                PermissionError(13, "Permission denied", "hutch.json"),
                Path("hutch.json"),
            ),
            ProblemSlug.INVALID_CONFIGURATION,
            id="invalid_configuration",
        ),
        param(
            ReturnCode.NAMESERVER_LOOKUP_FAILED,
            nameserver_lookup_failed(
                "cariad.engineering",
                "The DNS operation timed out.",
            ),
            ProblemSlug.NAMESERVER_LOOKUP_FAILED,
            id="nameserver_lookup_failed",
        ),
        param(
            ReturnCode.NAMESERVERS_NOT_SET,
            nameservers_not_set(
                domain="cariad.engineering",
                expected=("coco.bunny.net", "kiki.bunny.net"),
                live=("ns1.example.com", "ns2.example.com"),
            ),
            ProblemSlug.NAMESERVERS_NOT_SET,
            id="nameservers_not_set",
        ),
        param(
            ReturnCode.NO_DNS_ZONE,
            no_dns_zone("cariad.engineering"),
            ProblemSlug.NO_DNS_ZONE,
            id="no_dns_zone",
        ),
        param(
            ReturnCode.NO_DNS_ZONE_NAMESERVERS,
            no_dns_zone_nameservers("cariad.engineering"),
            ProblemSlug.NO_DNS_ZONE_NAMESERVERS,
            id="no_dns_zone_nameservers",
        ),
        param(
            ReturnCode.TOO_MANY_EDGE_RULES,
            too_many_edge_rules(51, 50, Path("hutch.json")),
            ProblemSlug.TOO_MANY_EDGE_RULES,
            id="too_many_edge_rules",
        ),
    ],
)
def test_exit_code_and_slug(
    exit_code: ReturnCode,
    problem: Problem,
    slug: ProblemSlug,
) -> None:
    """Test that a problem has its exit code and the slug of its documentation page."""

    assert problem.exit_code == exit_code
    assert problem.slug is slug


@mark.parametrize(
    "problem",
    [
        param(
            caching_not_accounted_for(
                Path("build"),
                {
                    "html~": (Path("index.html~"),),
                    "png": (Path("cat.png"),),
                },
                Path("hutch.json"),
            ),
            id="caching_not_accounted_for",
        ),
        param(
            domains_in_different_pull_zones(
                "cariad.engineering",
                "www.cariad.engineering",
            ),
            id="domains_in_different_pull_zones",
        ),
        param(
            invalid_configuration(
                PermissionError(13, "Permission denied", "hutch.json"),
                Path("hutch.json"),
            ),
            id="invalid_configuration",
        ),
        param(
            nameserver_lookup_failed(
                "cariad.engineering",
                "The DNS operation timed out.",
            ),
            id="nameserver_lookup_failed",
        ),
        param(
            nameservers_not_set(
                domain="cariad.engineering",
                expected=("coco.bunny.net", "kiki.bunny.net"),
                live=("ns1.example.com", "ns2.example.com"),
            ),
            id="nameservers_not_set",
        ),
        param(
            nameservers_not_set(
                domain="cariad.engineering",
                expected=("coco.bunny.net", "kiki.bunny.net"),
                live=(),
            ),
            id="nameservers_not_set__no_nameservers",
        ),
        param(
            no_dns_zone("cariad.engineering"),
            id="no_dns_zone",
        ),
        param(
            no_dns_zone_nameservers("cariad.engineering"),
            id="no_dns_zone_nameservers",
        ),
        param(
            too_many_edge_rules(51, 50, Path("hutch.json")),
            id="too_many_edge_rules",
        ),
    ],
)
def test_styles(problem: Problem) -> None:
    """Test that a problem only uses styles that exist."""

    render(problem.explanation, COLOR)
    render(problem.resolution, COLOR)
