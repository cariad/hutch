# Configuration

Hutch reads its configuration from `hutch.json` in the directory you run it in.

The file is optional. Without it, Hutch uses its defaults, which are explained in [Opinions](opinions.md).

A change to your configuration takes effect the next time you [deploy](deploying.md). If you remove something from your configuration, the deployment removes it from your website too.

## Caching

`immutable` lists the filename extensions of files that never change, which are cached for a year.

```json
{
  "immutable": [
    "avif",
    "svg"
  ]
}
```

These extensions are added to Hutch's [defaults](opinions.md#caching).

Each extension needs two [edge rules](#edge-rules).

To find files that your configuration doesn't cache for a year, [check your website's immutability](checking-immutability.md).

## Content types

`content_types` sets the content type of files by their filename extension.

```json
{
  "content_types": {
    "mjs": "text/javascript",
    "otf": "font/otf",
    "ttf": "font/ttf"
  }
}
```

These content types are added to Hutch's [defaults](opinions.md#content-types). If you set the content type of an extension that Hutch already has a default for, yours is used instead.

Each content type needs one [edge rule](#edge-rules).

### Fonts

Hutch [doesn't set content types for OpenType or TrueType fonts](opinions.md#no-content-types-for-opentype-or-truetype-fonts). To serve them:

```json
{
  "content_types": {
    "otf": "font/otf",
    "ttf": "font/ttf"
  }
}
```

### JavaScript modules

Hutch [doesn't set a content type for JavaScript modules](opinions.md#no-content-type-for-javascript-modules). To serve them:

```json
{
  "content_types": {
    "mjs": "text/javascript"
  }
}
```

## Edge rules

Hutch gives your website's pull zone two edge rules for its redirects, one for each [content type](#content-types), and two for each extension of [immutable files](#caching). Hutch's defaults need 9 edge rules.

bunny.net allows a pull zone [50 edge rules](https://bunny.net/docs/cdn/limits) by default, so a configuration that needs more than 50 [stops the deployment](problems/too-many-edge-rules.md) before anything is changed.

If bunny.net's support has raised your limit, set `maximum_edge_rules` to your new limit:

```json
{
  "maximum_edge_rules": 100
}
```
