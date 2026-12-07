# Checking immutability

Hutch caches files for a year only when their extensions are [immutable](opinions.md#caching). Every other file is cached for five minutes, and browsers ask bunny.net for a fresh copy every time.

If you add a new kind of file to your website, such as your first `.png`, and forget to make `png` immutable, your PNGs are cached for five minutes instead of a year. Check your website's immutability before you publish it to catch this.

## Checking with the command line

Pass your website's build directory to `--check-immutable`:

```bash
hutch --check-immutable build
```

Hutch reads `hutch.json` from the working directory, just like a deployment does, and looks for files it wouldn't cache for a year. If it finds any, it lists them by extension, naming up to three of each, and stops with [exit code 13](problems/files-not-immutable.md).

Hutch also lists every extension it finds, by how long it would cache those files:

```text
Immutable: css, webp, and woff2
5-minute cache: html, ico, and xml
```

Some files keep their addresses when they change, so they should be cached for five minutes, which lets a change go live quickly. The check always ignores the most common of these:

- `.html` files, such as your pages.
- `.ico` files, such as your favicon.
- `.xml` files, such as your feeds and sitemap.

Pass the extensions of any other files like these to `--ignore`:

```bash
hutch --check-immutable build --ignore txt webmanifest
```

Extensions are passed without leading dots, in lowercase.

The check doesn't need a bunny.net API key.

## What the check looks at

- **Every file**, in the directory and all of its subdirectories, including hidden ones. Linked directories aren't followed. If Hutch can't read a subdirectory, the check fails rather than skip it.
- **Extensions, in any case.** bunny.net ignores case when it matches extensions, so a `.CSS` file is as immutable as a `.css` one.
- **Only the last extension.** `archive.tar.gz` has the extension `gz`.
- **Not files without an extension.** These are always cached for five minutes, because bunny.net can't match them by extension, so the check doesn't report them.
- **Your configuration, not your website.** When you make an extension immutable in `hutch.json`, the check passes straight away, but bunny.net caches those files for a year only after you [deploy](deploying.md) again.

A page that's served from a directory, such as `about/index.html` at `/about/`, is always cached for five minutes, because its address has no extension.
