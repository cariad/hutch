# Opinions

Hutch is **highly-opinionated** and **intentionally not very configurable**.

## Caching

By default, Hutch has bunny.net cache your files for five minutes, and has browsers ask bunny.net for a fresh copy every time. A change to your website is live within five minutes.

Hutch treats `.css`, `.webp`, and `.woff2` files as immutable, and caches them for a year, both at bunny.net and in browsers, so your pages load faster. Browsers are told that these files never change, so they don't check for a new copy, even when you reload a page. When you change one of these files, you must give it a new filename, otherwise visitors will keep getting the old one.

Responses for missing files and errors aren't cached, so a file that's missing now can still be added later, and visitors don't keep a failure.

You can choose which files are immutable in your [configuration](configuration.md#caching).

## Content types

bunny.net recognises and sets the correct `Content-Type` header for most of the files you'll be hosting. Hutch needs to set content types only for files that bunny.net doesn't recognise.

By default, Hutch only sets the content type of `.webmanifest` files, to `application/manifest+json`.

You can set more content types, or change Hutch's, in your [configuration](configuration.md#content-types).

### No content type for JavaScript modules

Hutch doesn't set a content type for `.mjs` JavaScript modules, because Hutch doesn't support JavaScript by default.

If your website does use JavaScript modules, [set their content type](configuration.md#javascript-modules).

### No content types for OpenType or TrueType fonts

Hutch doesn't set content types for `.otf` or `.ttf` fonts, because your website should use WOFF2 fonts instead.

Every current browser supports [WOFF2](https://caniuse.com/woff2), and WOFF2 fonts are compressed, so they're smaller and faster to download than OpenType or TrueType fonts.

If you need to serve OpenType or TrueType fonts anyway, [set their content types](configuration.md#fonts).

## DNS records

Each of your website's [two domains](#domains) has one `CNAME` record, which points at your website's pull zone.

A deployment removes any other `A`, `AAAA`, or `CNAME` record that either domain has, because it would send your visitors somewhere else. Records of other types, such as `MX` and `TXT`, are left alone.

## Domains

Every website has two domains: the one you deploy, and a `www` partner that redirects to it.

| You deploy              | Redirects to it from    |
| -                       | -                       |
| `example.com`           | `www.example.com`       |
| `www.example.com`       | `example.com`           |
| `blog.example.com`      | `www.blog.example.com`  |
| `www.blog.example.com`  | `blog.example.com`      |

### Switching domains

To switch your website to its other domain, deploy that one:

```bash
hutch www.example.com
```

Hutch turns the redirect around, and leaves everything else as it is. Your website keeps its storage zone and pull zone, so the pull zone keeps the name it was created with.

Browsers remember a permanent redirect, so a visitor who was redirected before you switched could be sent back and forth until they clear their cache.

## Edge rules

Hutch owns your website's pull zone's edge rules. A deployment adds the edge rules that are missing, and removes every other edge rule that bunny.net lets it delete, including any you added in the bunny.net dashboard.

## Settings

A deployment resets these settings of your website's pull zone if they've changed:

- The cache times described in [Caching](#caching), and serving a stale copy while a file updates or the origin is offline.
- Delivery from every region.
- The minimum TLS version.
- The origin, which is your website's storage zone.
- The pricing tier.

It also resets your storage zone's 404 page to `/404.html`.
