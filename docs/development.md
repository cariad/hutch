# Development setup

!!! warning "Contributors only"

    You don't need this document if you just want to use Hutch. See [Introduction](index.md) instead.

    If you're reading this to contribute a code change to this project, please read [Contributing](contributing.md) first.

## Prerequisites

- [mise](https://mise.jdx.dev/)

## Initial setup

1. Clone the repository.

    ```shell
    git clone https://github.com/cariad/hutch.git
    cd hutch
    ```

1. Trust the project's mise configuration, and install its tools.

    ```shell
    mise trust
    mise install
    ```

Run your local copy of the command line tool:

```shell
uv run hutch
```

## Linting

```shell
mise run lint
```

Many problems can be fixed automatically:

```shell
mise run fix
```

## Testing

```shell
mise run test
```

## Documentation

This documentation site is built from `docs/` by [Zensical](https://zensical.org), and configured in `zensical.toml`.

To preview the site at <http://localhost:8000/hutch/> while you edit it:

```shell
mise run docs:serve
```

CI builds the site in strict mode, so a warning, such as a broken link, fails the build. To check the build before you push:

```shell
mise run docs:build
```
