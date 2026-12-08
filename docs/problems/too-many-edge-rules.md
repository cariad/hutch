# Too many edge rules

## Problem

Hutch's [configuration](../configuration.md) needs more edge rules than your website's pull zone is allowed.

Hutch gives your pull zone two edge rules for its redirects, one for each content type, and two for each extension of immutable files. bunny.net allows a pull zone 50 edge rules by default, so Hutch stops before it changes anything rather than fail partway through a deployment.

## Resolution

1. In your configuration file, remove [content types](../configuration.md#content-types), or extensions of [immutable files](../configuration.md#caching).

1. If bunny.net's support has raised your limit on edge rules, [set `maximum_edge_rules`](../configuration.md#edge-rules) to your new limit instead.

1. Run Hutch again.
