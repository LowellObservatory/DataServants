"""DataServants: tools for wrangling astronomical data.

A collection of "servant" modules for handling data spread across a
variety of data-generating host machines (the Lowell Observatory
seismic and weather instrument fleet). Each servant has a
personality-themed name and a job:

- ``abu``: The Data Gatherer - pulls data off remote machines and
  republishes it (broker, file watchers, weather station parsers).
- ``alfred``: The Instrument Monitor - pings instrument hosts.
- ``iago``: The AMQ Listener - consumes broker messages and dispatches
  them to per-station parsers.
- ``mandos``: The Task Runner - verifies old remote data is safely
  stored before it can be cleaned.
- ``wadsworth``: The Data Butler - buttles (archives) new data from
  instrument hosts.
- ``yvette``: The Data Maid - lives on the target machines; hashing,
  manifests, and system stats on request.
"""

__version__ = "0.5.0"
