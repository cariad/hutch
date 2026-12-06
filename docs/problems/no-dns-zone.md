# No DNS zone

## Problem

Hutch needs to create DNS records for your domain, but your bunny.net account doesn't have a DNS zone for it or any domain above it.

For example, Hutch can create the records for `blog.example.com` in a DNS zone for `blog.example.com` or `example.com`.

## Resolution

1. Follow bunny.net's [DNS quickstart](https://bunny.net/docs/dns/quickstart) to create a DNS zone for the domain you registered, such as `example.com`.

1. Wait 48 hours for the change to take effect.

1. Run Hutch again.
