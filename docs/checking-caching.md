# Checking caching

Hutch caches files for a year only when their extensions are [immutable](opinions.md#caching). Every other file is cached for five minutes, and browsers ask bunny.net for a fresh copy every time.

If you add a new kind of file to your website, such as your first `.png`, and forget to make `png` immutable, your PNGs are cached for five minutes instead of a year. Check your website's caching before you publish it to catch this.

The check passes when your configuration accounts for every file's extension, by listing it as either [immutable or mutable](configuration.md#caching). Mutable files keep their addresses when they change, such as your pages, so they're meant to be cached for five minutes.

## Checking with the command line

Pass your website's build directory to `--check-caching`:

```bash
hutch --check-caching build
```

Hutch [finds its configuration file](configuration.md) just like a deployment does, and looks for files with extensions that your configuration doesn't account for. If it finds any, it lists them by extension, naming up to three of each, and stops with [exit code 13](problems/caching-not-accounted-for.md).

To read a different configuration file, pass its path to `--config`:

```bash
hutch --check-caching build --config example.hutch.json
```

Hutch also lists every extension it finds, by how long it would cache those files:

```text
Immutable: css, webp, and woff2
5-minute cache: html, ico, and xml
```

The check doesn't need a bunny.net API key.

## Checking with Python

Make a `Hutch` with the path to your configuration file, then pass your website's build directory to `check_caching`:

```python
from hutch import Hutch

hutch = Hutch(config_file="example.hutch.json")

hutch.check_caching("build")
```

`check_caching` returns nothing and prints nothing when the check passes. When it finds files with extensions that your configuration doesn't account for, it lists every extension it found, prints the same [problem](problems/caching-not-accounted-for.md) as the command line does, then raises `CachingNotAccountedFor`:

```python
from hutch import CachingNotAccountedFor, Hutch

hutch = Hutch(config_file="example.hutch.json")

try:
    hutch.check_caching("build")

except CachingNotAccountedFor:
    raise SystemExit(1)
```

`config_file` is optional. Without it, Hutch [finds its configuration file](configuration.md), and uses its defaults if it doesn't find one. If you do pass a path, and the file doesn't exist, `Hutch` raises `FileNotFoundError`.

## What the check looks at

- **Every file**, in the directory and all of its subdirectories, including hidden ones. Linked directories aren't followed. If Hutch can't read a subdirectory, the check fails rather than skip it.
- **Extensions, in any case.** bunny.net ignores case when it matches extensions, so a `.CSS` file is as immutable as a `.css` one.
- **Only the last extension.** `archive.tar.gz` has the extension `gz`.
- **Not files without an extension.** These are always cached for five minutes, because bunny.net can't match them by extension, so the check doesn't report them.
- **Your configuration, not your website.** When you make an extension immutable in your configuration, the check passes straight away, but bunny.net caches those files for a year only after you [deploy](deploying.md) again.

A page that's served from a directory, such as `about/index.html` at `/about/`, is always cached for five minutes, because its address has no extension.
