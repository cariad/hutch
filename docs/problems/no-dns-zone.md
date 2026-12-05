# No DNS zone

`hutch` stops with exit code `4` when your bunny.net account doesn't have a DNS zone for your website's domain.

## Problem

`hutch` creates your website's DNS records for you, but it can only do that when bunny.net manages your domain's DNS.

`hutch` will not set this up for you, because you are responsible for migrating your domain records, and only you can update the domain's nameservers at your registrar.

## Resolution

1. Follow bunny.net's [DNS quickstart](https://bunny.net/docs/dns/quickstart) to import your domain into a DNS zone.

1. Wait 48 hours for your updated domain records to propagate.

1. Run `hutch` again.
