# Configuration

Hutch looks for configuration with these names in these locations:

Filenames:

1. `hutch.json`
1. `.hutch.json`

Directories:

1. The directory you run Hutch in
1. `.config` in that directory
1. Your home directory

The file is optional. Without it, Hutch uses its defaults, which are explained in [Opinions](opinions.md).

To read a different file, pass its path to `--config`:

```bash
hutch example.com --config example.hutch.json
```

To start a configuration file with Hutch's default content types and extensions, run `--init`:

```bash
hutch --init
```

That writes `hutch.json`, or the path you pass to `--init`. If the file already exists, Hutch leaves it alone and stops with exit code 14.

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

These extensions replace Hutch's [defaults](opinions.md#caching), so list `css`, `webp`, and `woff2` too if you still want them to be immutable. An empty list means that no files are immutable.

Each extension needs two [edge rules](#edge-rules).

`mutable` lists the filename extensions of files that keep their addresses when they change, such as your pages, so they're meant to be cached for five minutes.

```json
{
  "mutable": [
    "html",
    "ico",
    "txt",
    "xml"
  ]
}
```

These extensions replace Hutch's defaults too, which are `html`, `ico`, and `xml`. An empty list means that no files are mutable.

`mutable` doesn't change how your website is cached, because every file that isn't immutable is cached for five minutes. It tells the [caching check](checking-caching.md) which files you mean to be cached for five minutes, so the check can find the files you forgot to make immutable.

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
