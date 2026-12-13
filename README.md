Check one saved DNAME line for a single absolute domain name.

![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run from the repository:

```sh
python3 -B -m dname_rr_check samples/clean.txt
```

```text
name: target.sample.test.
```

Or run and install from Git:

```sh
uvx --from git+https://github.com/bde-labs/dname-rr-check dname-rr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/dname-rr-check
```

The installed command is `dname-rr-check <file>`. The module can also run as
`python3 -B -m dname_rr_check.cli <file>`.

## What it checks

The tool reads one saved line and checks its absolute target name. A valid line
exits 0. An invalid line prints an error and exits 1. A bad invocation or an
unreadable file prints an error to stderr and exits 2.

## Scope and non-goals

It does not query DNS, load a zone, or publish a record.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` to test offline.
