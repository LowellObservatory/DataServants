# -*- coding: utf-8 -*-
#
# Configuration file for the Sphinx documentation builder.
#
# This file only contains a selection of the most common options. For a full
# list see the documentation: http://www.sphinx-doc.org/en/stable/config

# -- Path setup --------------------------------------------------------------

# Put the repository root on sys.path so autodoc can import the
# ``dataservants`` package and the top-level driver scripts (Abu, Alfred, ...).
import os
import sys

sys.path.insert(0, os.path.abspath('../..'))

# -- Project information -----------------------------------------------------

project = 'DataServants'
# pylint: disable-next=redefined-builtin  # 'copyright' is a Sphinx config contract (HTML footer text)
copyright = '2018-2026, Ryan T. Hamilton'
author = 'Ryan T. Hamilton'

# The short X.Y version
version = '0.5'
# The full version, including alpha/beta/rc tags
release = '0.5'

# -- General configuration ---------------------------------------------------

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.githubpages',
    'sphinx.ext.intersphinx',
]

# The docstrings in this codebase use Google-style sections (Args:/Returns:).
napoleon_google_docstring = True
napoleon_use_param = False
napoleon_use_ivar = True

intersphinx_mapping = {'python': ('https://docs.python.org/3', None)}

source_suffix = '.rst'
master_doc = 'index'
language = 'en'

exclude_patterns = []

pygments_style = 'sphinx'

# Third-party and cross-repo imports used by the documented modules. They are
# mocked so the docs build is self-contained: only Sphinx itself needs to be
# installed (see docs/requirements.txt), and the build never touches a
# broker, instrument, or remote host.
autodoc_mock_imports = [
    'ligmos',
    'ligmos.utils',
    'ligmos.workers',
    'numpy',
    'pytz',
    'requests',
    'requests.auth',
    'requests.exceptions',
    'xmltodict',
]

autodoc_member_order = 'bysource'

# -- Options for HTML output -------------------------------------------------

html_theme = 'sphinx_rtd_theme'

# Base URL of the deployed GitHub Pages site; sphinx.ext.githubpages uses it
# to make all links absolute.
html_baseurl = 'https://lowellobservatory.github.io/DataServants/'

htmlhelp_basename = 'DataServantsdoc'

# -- Options for LaTeX output ------------------------------------------------

latex_documents = [
    (master_doc, 'DataServants.tex', 'DataServants Documentation',
     'Ryan T. Hamilton', 'manual'),
]

# -- Options for manual page output ------------------------------------------

man_pages = [
    (master_doc, 'dataservants', 'DataServants Documentation',
     [author], 1),
]

# -- Options for Texinfo output ----------------------------------------------

texinfo_documents = [
    (master_doc, 'DataServants', 'DataServants Documentation',
     author, 'DataServants',
     'Data servants for wrangling astronomical data.',
     'Miscellaneous'),
]
