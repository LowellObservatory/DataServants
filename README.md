# DataServants

[![Tests](https://github.com/LowellObservatory/DataServants/actions/workflows/tests.yml/badge.svg)](https://github.com/LowellObservatory/DataServants/actions/workflows/tests.yml)
[![Docs](https://github.com/LowellObservatory/DataServants/actions/workflows/docs.yml/badge.svg)](https://github.com/LowellObservatory/DataServants/actions/workflows/docs.yml)
[![CodeQL](https://github.com/LowellObservatory/DataServants/actions/workflows/codeql-analysis.yml/badge.svg)](https://github.com/LowellObservatory/DataServants/actions/workflows/codeql-analysis.yml)

Tools for wrangling astronomical instrument data across the Lowell
Observatory's fleet of data-generating host machines.

DataServants is a cast of "servant" worker programs — each with a
personality name and one job — that collect instrument data (weather
stations, seismic stations, power meters, air-quality sensors), move
it between machines, republish it on [ActiveMQ](https://activemq.apache.org/classic)
topics, and store it in [InfluxDB](https://www.influxdata.com). All
the shared plumbing (config parsing, broker and database
connections, SSH, the worker loop) lives in the sibling project
[ligmos](https://github.com/LowellObservatory/ligmos).

**Documentation:** <https://lowellobservatory.github.io/DataServants/>

## The servants

| Driver | Servant | Job |
| ------ | ------- | --- |
| `Abu.py` | The Kleptomaniac Monkey | Scrapes instrument data (weather stations, power meters, air-quality sensors, local files) and republishes it as XML packets on ActiveMQ topics |
| `Alfred.py` | The Instrument Monitor | Pings instrument hosts (plus a set of extra network targets) and records the results in InfluxDB |
| `Iago.py` | The ActiveMQ Parrot | Consumes the instrument topics (LDT, OMSPDU, LOIS, Mesa, MarsHill) and writes the payloads to InfluxDB |
| `Jester.py` | A Useful Idiot | Snooping consumer on the DCT broker; records whatever it sees into the DCT database (a debugging aid) |
| `Mandos.py` | The Judge of Data | Verifies that "old" remote data is safely stored locally before it may be cleaned; checks remote free space |
| `Wadsworth.py` | The Data Butler | Checks free space on the instrument hosts and archives ("buttles") their new data locally over rsync |
| `Yvette.py` | The Data Maid | The remote-side half of the file servants: hash checks, manifests, free space, tidying. Runs directly on a target machine or is invoked over SSH by Mandos and Wadsworth |

The `dataservants/` package holds one subpackage per servant
(`dataservants/<name>/`); the top-level `*.py` scripts are their
drivers.

## How the data flows

Instrument → **Abu** scrapes it and publishes to an AMQ topic →
**Iago** consumes it into InfluxDB. File data moves the other way:
**Wadsworth** rsyncs new data off the instrument hosts, **Mandos**
verifies that old data is safe before it is cleaned up, and
**Alfred**/**Yvette** keep tabs on host health and disk space.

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
`xxhash` fast-hashing extra (without it, the file-hashing routines
fall back to stdlib `sha1`):

```bash
pip install -e ".[hashing]"
```

## Usage

Each servant is a long-running worker driven by a configuration file
in `./config/`, plus the shared `passwords.conf`:

1. Copy the relevant `-TEMPLATE` file from `config/` to its plain
   name (`abu.conf`, `alfred.conf`, `iago.conf`, `wadsworth.conf`,
   ...) and fill in your hosts, brokers, and databases.
2. Run the driver from the repo root:

   ```bash
   python Abu.py   # reads ./config/abu.conf
   ```

Each driver extends the shared ligmos argument set with
servant-specific options — see `--help` on any of them. Mandos
deliberately reuses Wadsworth's configuration, since the two share
the same instrument hosts.

## Development

- **Tests** — `pip install -e ".[test]" && pytest`. The CI matrix
  runs the import smoke tests on Python 3.10 through 3.14 for every
  pull request.
- **Lint** — `pylint dataservants` (config in `pylintrc`, same gate as
  ligmos); runs on every pull request.
- **Docs** — `pip install -r docs/requirements.txt && sphinx-build
  -b html -W docs/source docs/_build/html`. CI builds with `-W`
  (warnings as errors) on every pull request and deploys the built
  site to [GitHub Pages](https://lowellobservatory.github.io/DataServants/)
  from master.
- **Security** — CodeQL analysis runs on pull requests and weekly
  (see `.github/workflows/`).

## Layout

```
DataServants/
├── <Name>.py          # servant drivers (Abu, Alfred, Iago, ...)
├── dataservants/      # the package: one subpackage per servant
├── config/            # configuration file templates
├── tests/             # pytest suite
├── docs/              # Sphinx source
├── datatests/         # captured data fixtures
└── toymodels/         # throwaway experiments
```

## License

MPL 2.0 — see [LICENSE.txt](LICENSE.txt).
