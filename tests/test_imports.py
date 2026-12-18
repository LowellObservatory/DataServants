"""Every module in the package must import cleanly.

Smoke test: walk the ``dataservants`` package and import each module
in a clean environment, so dependency breakage (missing or renamed
imports, stdlib removals on newer Pythons) is caught in CI.
"""
import importlib
import pkgutil

import dataservants


def test_all_modules_import():
    failures = []
    for modinfo in pkgutil.walk_packages(dataservants.__path__,
                                         prefix="dataservants."):
        if modinfo.name.endswith(".__init__"):
            continue
        try:
            importlib.import_module(modinfo.name)
        except Exception as err:  # noqa: BLE001 - report, don't die
            failures.append("%s: %r" % (modinfo.name, err))
    assert failures == [], "Modules failed to import:\n" + "\n".join(
        failures)


def test_package_version_attribute():
    assert hasattr(dataservants, "__version__")
    assert isinstance(dataservants.__version__, str)
    assert len(dataservants.__version__) > 0
