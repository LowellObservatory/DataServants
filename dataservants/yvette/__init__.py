"""Yvette: the data maid.

This package holds Yvette's self-contained data tasks (file hashing
and manifest management, remote command execution, system tidy-up)
and her command-line argument setup.
"""

from . import filehashing
from . import parseargs
from . import remote
from . import tasks
from . import tidy
