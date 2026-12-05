from collections.abc import Callable, Mapping

from hutch.problem import Problem
from hutch.problem_slug import ProblemSlug
from hutch.request import Request

from .nameserver_lookup_failed import nameserver_lookup_failed
from .nameservers_not_set import nameservers_not_set
from .no_dns_zone import no_dns_zone

PROBLEMS: Mapping[ProblemSlug, Callable[[Request], Problem]] = {
    ProblemSlug.NO_DNS_ZONE: lambda request: no_dns_zone(request.domain),
}
"""Makes each problem for a request."""

__all__ = [
    "nameserver_lookup_failed",
    "nameservers_not_set",
    "no_dns_zone",
]
