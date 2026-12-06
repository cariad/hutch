# Invalid configuration

## Problem

Hutch needs to read its configuration from `hutch.json` in the working directory, but couldn't. Either the file couldn't be read, it isn't valid JSON, or it doesn't describe a configuration that Hutch understands.

## Resolution

1. Fix `hutch.json`, using the reasons that Hutch listed. See [Configuration](../configuration.md) for what the file can contain.

1. Run Hutch again.
