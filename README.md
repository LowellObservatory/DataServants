# DataServants

For dealing with data

## Installation

Requires Python 3.10 or newer.

```bash
pip install .
```

This installs `dataservants` along with its dependencies. Note that
`ligmos` is a sibling project that is not on PyPI, so it is pulled
directly from [GitHub](https://github.com/LowellObservatory/ligmos)
at install time.

For a full development setup, install editable and add the optional
`xxhash` fast-hashing extra (without it, the file hashing routines
fall back to stdlib `sha1`):

```bash
pip install -e ".[hashing]"
```
