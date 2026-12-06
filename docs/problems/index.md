# Problems

When a Hutch deployment fails, it'll link to one of these pages to help you solve the problem, then stop with a non-zero exit code.

| Problem                                                               | Exit code |
| -                                                                     | -         |
| [Invalid configuration](invalid-configuration.md)                     | 5         |
| [No DNS zone](no-dns-zone.md)                                         | 6         |
| [No DNS zone nameservers](no-dns-zone-nameservers.md)                 | 7         |
| [Nameserver lookup failed](nameserver-lookup-failed.md)               | 8         |
| [Nameservers not set](nameservers-not-set.md)                         | 9         |
| [Domains in different pull zones](domains-in-different-pull-zones.md) | 10        |

Hutch also stops with exit code 11 when you [don't confirm a deployment's changes](../deploying.md#confirming-the-changes). Nothing is wrong, and nothing was changed.
