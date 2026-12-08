# Caching not accounted for

## Problem

You [checked your website's caching](../checking-caching.md), and some of its files have extensions that your [configuration](../configuration.md#caching) doesn't account for. bunny.net would cache these files for five minutes, and browsers would ask bunny.net for a fresh copy every time, and Hutch can't tell whether you mean that.

Hutch lists the files by extension, naming up to three of each.

## Resolution

1. If a file's extension has anything but the letters a to z and the digits 0 to 9, such as `index.html~`, rename the file, because Hutch's configuration can't list that extension. Uppercase letters are fine.

1. If files with an extension never change, add the extension to `immutable` in your [configuration](../configuration.md#caching), then [deploy](../deploying.md) your website so bunny.net caches them for a year.

    Browsers never ask for a fresh copy of an immutable file, so a changed immutable file needs a new filename. A query string such as `?v=2` doesn't help, because bunny.net ignores query strings when it caches. Each immutable extension also needs two [edge rules](../configuration.md#edge-rules).

1. Otherwise, add the extension to `mutable` in your [configuration](../configuration.md#caching), which tells the check that these files are meant to be cached for five minutes.

1. Run the check again.
