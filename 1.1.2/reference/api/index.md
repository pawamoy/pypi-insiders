# pypi\_insiders

PyPI Insiders package.

Self-hosted PyPI server with automatic updates for Insiders versions of projects.

Modules:

- **`cli`** –

  Deprecated. Import from `pypi_insiders._internal.cli` instead.
- **`defaults`** –

  Deprecated. Import from `pypi_insiders._internal.defaults` instead.
- **`logger`** –

  Deprecated. Import from `pypi_insiders._internal.logger` instead.
- **`repos`** –

  Deprecated. Import from `pypi_insiders._internal.repos` instead.
- **`server`** –

  Deprecated. Import from `pypi_insiders._internal.server` instead.
- **`update`** –

  Deprecated. Import from `pypi_insiders._internal.update` instead.
- **`watcher`** –

  Deprecated. Import from `pypi_insiders._internal.watcher` instead.

Functions:

- **`get_parser`** –

  Return the CLI argument parser.
- **`main`** –

  Run the main program.

## get\_parser

```
get_parser() -> ArgumentParser
```

Return the CLI argument parser.

Returns:

- `ArgumentParser` –

  An argparse parser.

## main

```
main(args: list[str] | None = None) -> int
```

Run the main program.

This function is executed when you type `pypi-insiders` or `python -m pypi_insiders`.

Parameters:

- ### **`args`**

  (`list[str] | None`, default: `None` ) –

  Arguments passed from the command line.

Returns:

- `int` –

  An exit code.
