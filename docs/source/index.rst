.. DataServants documentation master file, created by sphinx-quickstart.

Welcome to DataServants's documentation!
========================================

DataServants is a collection of "data servants" that wrangle astronomical
data at Lowell Observatory. Each servant is a top-level driver script that
reads a config file (see the ``config/`` directory in the repository) and
spawns worker processes to poll instruments (weather stations, power meters,
air-quality sensors, photometers), consume broker messages, or transfer
files between hosts. Data is published to an ActiveMQ broker and/or
InfluxDB.

.. toctree::
   :maxdepth: 2
   :caption: API reference:

   The dataservants package <dataservants>
   Top-level driver scripts <scripts>
   Example and diagnostic scripts <examples>

.. note::

   Two parts of the repository are intentionally not autodoc'd: the
   ``toymodels`` package (throwaway test scripts and retired example
   drivers, no package ``__init__.py``) and ``confDebugging.py`` (it
   opens broker connections at import time). Their modules are still
   documented in source.

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
