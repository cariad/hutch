# Deploying

Hutch has two commands, and both take the domain of your website.

`preview` shows what a deployment would change, without changing anything:

```bash
hutch preview example.com
```

`deploy` makes the changes:

```bash
hutch deploy example.com
```

## What a deployment does

A deployment compares what's in your bunny.net account with what Hutch wants, and changes only the difference. Each step ends with what happened:

| Deploy    | Preview        | Meaning                                    |
| -         | -              | -                                          |
| `OK`      | `OK`           | Nothing needed to change.                  |
| `CREATED` | `WOULD CREATE` | Something was missing.                     |
| `REMOVED` | `WOULD REMOVE` | Something was there that shouldn't be.     |
| `UPDATED` | `WOULD UPDATE` | Something was there, but wasn't right.     |

Hutch doesn't keep a record of what it deployed. Your bunny.net account is the only source of truth, so you can deploy from any machine.

## Deploying again

You can deploy as often as you like. A deployment of a website that's already as Hutch wants it changes nothing, and every step ends with `OK`.

Deploy again to pick up a change to your [configuration](configuration.md), to [switch your website's domain](opinions.md#switching-domains), or to repair something that was changed in the bunny.net dashboard.

## After a failed deployment

If a deployment fails partway, fix the problem and deploy again. Hutch finds what the failed deployment created, and carries on from where it stopped.

Hutch recognises a storage zone or pull zone from an unfinished deployment by its name, which is your domain with hyphens for its dots, a hyphen, and the time it was created, such as `example-com-20261205123456`. A hyphen in your domain itself is doubled, so `my-site.com` becomes `my--site-com`.

## What Hutch takes over

Hutch is [highly-opinionated](opinions.md), and a deployment makes your website match those opinions. Preview first if your domain already has DNS records, or a pull zone that Hutch didn't create.

A deployment:

- Replaces the `A`, `AAAA`, and `CNAME` records of [your website's two domains](opinions.md#domains). Other records, such as `MX` and `TXT`, are left alone.
- Removes every edge rule from your website's pull zone that Hutch doesn't want and bunny.net lets it delete, including any you added yourself.
- Resets the pull zone's [settings](opinions.md#settings) that Hutch has an opinion on.

Hutch never deletes a storage zone, a pull zone, or a pull zone's hostname.
