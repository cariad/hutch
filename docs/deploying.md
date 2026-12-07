# Deploying

To deploy infrastructure to host a website, give Hutch its domain:

```bash
hutch example.com
```

Hutch reads what's in your bunny.net account, shows you the changes it wants to make, and makes them only when you say so.

## Reading the changes

Hutch lists every change before it makes any of them, in the order it'll make them:

```text
Changes to example.com:

  + Create a storage zone
  + Create a pull zone
  - Remove A record 203.0.113.10 from example.com
  + Point example.com at the pull zone
  + Point www.example.com at the pull zone
  + Add example.com to the pull zone
  + Request a certificate for example.com
  + Add www.example.com to the pull zone
  + Request a certificate for www.example.com
  + Redirect www.example.com to example.com
  + Redirect the pull zone's b-cdn.net hostname to example.com
  + Serve .webmanifest files as application/manifest+json
  + Make .css files immutable
  + Make .webp files immutable
  + Make .woff2 files immutable

Type "yes" to deploy these changes:
```

Each change starts with a marker:

| Marker | Meaning                                              |
| -      | -                                                    |
| `+`    | Hutch will create something that's missing.          |
| `-`    | Hutch will remove something that shouldn't be there. |
| `~`    | Hutch will update something that isn't right.        |

## Confirming the changes

Type `yes` to deploy the changes. Any other answer changes nothing, and Hutch stops with exit code 12.

Hutch reads your answer from standard input. If there's no answer to read, such as in a script, nothing is changed.

Hutch prints each change as it makes it, numbered against the whole plan:

```text
[1/15] Create a storage zone
[2/15] Create a pull zone
[3/15] Remove A record 203.0.113.10 from example.com
```

When the changes are deployed, Hutch tells you:

```text
example.com is deployed.
```

Hutch doesn't keep a record of what it deployed. Your bunny.net account is the only source of truth, so you can deploy from any machine.

## Deploying again

You can run Hutch as often as you like. A website that's already as Hutch wants it has no changes to make, so Hutch doesn't ask you anything:

```text
example.com is up to date.
```

Deploy again to pick up a change to your [configuration](configuration.md), to [switch your website's domain](opinions.md#switching-domains), or to repair something that was changed in the bunny.net dashboard.

## After a failed deployment

If a change fails, Hutch stops, and tells you which change failed and which changes were deployed before it:

```text
This change failed, and might be partly deployed:

  + Request a certificate for www.example.com

Couldn't communicate with bunny.net

These changes were deployed before it:

  + Create a storage zone
  + Create a pull zone
  - Remove A record 203.0.113.10 from example.com
  + Point example.com at the pull zone
  + Point www.example.com at the pull zone
  + Add example.com to the pull zone
  + Request a certificate for example.com
  + Add www.example.com to the pull zone

Run Hutch again to see what's left.
```

Fix the problem and run Hutch again. Hutch finds what the failed deployment created, shows you only the changes that are left, and carries on from where it stopped when you type `yes`.

## What Hutch takes over

Hutch is [highly-opinionated](opinions.md), and a deployment makes your website match those opinions. Read the changes before you type `yes` if your domain already has DNS records, or a pull zone that Hutch didn't create.

A deployment:

- Replaces the `A`, `AAAA`, and `CNAME` records of [your website's two domains](opinions.md#domains). Other records, such as `MX` and `TXT`, are left alone.
- Removes every edge rule from your website's pull zone that Hutch doesn't want and bunny.net lets it delete, including any you added yourself.
- Resets the pull zone's [settings](opinions.md#settings) that Hutch has an opinion on.

Hutch never deletes a storage zone, a pull zone, or a pull zone's hostname.
