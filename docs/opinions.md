# Opinions

Hutch is **highly-opinionated** and **intentionally not very configurable**.

## Caching

By default, Hutch has bunny.net cache your files for five minutes, and has browsers ask bunny.net for a fresh copy every time. A change to your website is live within five minutes.

Hutch treats `.css`, `.webp`, and `.woff2` files as immutable, and caches them for a year, both at bunny.net and in browsers, so your pages load faster. Browsers are told that these files never change, so they don't check for a new copy, even when you reload a page. When you change one of these files, you must give it a new filename, otherwise visitors will keep getting the old one.

Responses for missing files and errors aren't cached, so a file that's missing now can still be added later, and visitors don't keep a failure.

You can make more files immutable in your [configuration](configuration.md#caching).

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

## Domains

Every website has two domains: the one you deploy, and a `www` partner that redirects to it.

| You deploy              | Redirects to it from    |
| -                       | -                       |
| `example.com`           | `www.example.com`       |
| `www.example.com`       | `example.com`           |
| `blog.example.com`      | `www.blog.example.com`  |
| `www.blog.example.com`  | `blog.example.com`      |
