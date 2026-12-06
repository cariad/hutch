# Domains in different pull zones

## Problem

Hutch needs your website's [two domains](../opinions.md#domains) to be hostnames of the same pull zone, but each is a hostname of a different pull zone.

Hutch never removes a hostname from a pull zone, so it can't choose between them for you.

## Resolution

1. In the bunny.net dashboard, find the two pull zones and choose the one to keep.

1. Remove the hostname from the other pull zone.

1. Run Hutch again.
