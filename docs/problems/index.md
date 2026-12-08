# Problems

When a Hutch deployment or [caching check](../checking-caching.md) fails, it'll link to one of these pages to help you solve the problem, then stop with a non-zero exit code.

| Problem                                                               | Exit code |
| -                                                                     | -         |
| [Invalid configuration](invalid-configuration.md)                     | 5         |
| [Too many edge rules](too-many-edge-rules.md)                         | 6         |
| [No DNS zone](no-dns-zone.md)                                         | 7         |
| [No DNS zone nameservers](no-dns-zone-nameservers.md)                 | 8         |
| [Nameserver lookup failed](nameserver-lookup-failed.md)               | 9         |
| [Nameservers not set](nameservers-not-set.md)                         | 10        |
| [Domains in different pull zones](domains-in-different-pull-zones.md) | 11        |
| [Caching not accounted for](caching-not-accounted-for.md)             | 13        |

Hutch also stops with exit code 12 when you [don't confirm a deployment's changes](../deploying.md#confirming-the-changes). Nothing is wrong, and nothing was changed.

Only [Invalid configuration](invalid-configuration.md), [Too many edge rules](too-many-edge-rules.md), and [Caching not accounted for](caching-not-accounted-for.md) stop a caching check.

`--init` stops with exit code 14 when the [configuration file](../configuration.md) already exists, rather than overwrite it.
